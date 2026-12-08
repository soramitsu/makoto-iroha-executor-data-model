"""Compare native supply permission scopes with Rust."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def build_reference(deps, output, source=HERE / "reference.rs"):
    index = deps.parent / ".fingerprint"
    for lib in sorted(deps.glob("libiroha_executor_data_model-*.rlib"), key=lambda f: f.stat().st_mtime, reverse=True):
        stamp = index / lib.stem.removeprefix("lib") / "lib-iroha_executor_data_model.json"
        if not stamp.is_file():
            continue
        native = []
        for artifact in (deps.parent / "build").glob("*/output"):
            for line in artifact.read_text(errors="replace").splitlines():
                if line.startswith("cargo:rustc-link-search="):
                    native.extend(["-L", line.split("=", 1)[1]])
        externs = {"iroha_executor_data_model": lib}
        for _, name, _, digest in json.loads(stamp.read_text())["deps"]:
            if name not in {"norito", "iroha_data_model"}:
                continue
            for record in index.glob(f"*/lib-{name}"):
                if record.read_text().strip() != digest.to_bytes(8, "little").hex():
                    continue
                path = deps / ("lib" + record.parent.name + ".rlib")
                if path.is_file():
                    externs[name] = path
                    break
        if len(externs) == 3:
            flags = [f for name, artifact in externs.items() for f in ("--extern", f"{name}={artifact}")]
            subprocess.run(["rustc", "--edition=2024", "-C", "strip=debuginfo",
                            source, "-L", f"dependency={deps}", *native, *flags, "-o", output], check=True)
            return
    raise ValueError("build iroha_executor_data_model and its original dependencies in the supplied Cargo target")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deps", required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--kamotsu", required=True, type=lambda p: Path(p).resolve())
    parser.add_argument("--reference", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="makoto-supply-permissions-") as temporary:
        root = Path(temporary).resolve()
        ref = args.reference or root / "reference"
        if args.reference is None:
            build_reference(args.deps, ref)
        reference = subprocess.run([ref], capture_output=True, text=True, check=True).stdout
        cases = []
        for line in reference.splitlines():
            op, chain, holder, definition, token, group = line.split()
            op, chain = int(op), int(chain)
            holder, definition, token, group = map(bytes.fromhex,(holder, definition, token, group))
            exact = b"WithDefinition" not in token
            for mode,wire in enumerate((token,group), start=1):
                def case(blob, kind=op, account=holder, asset=definition, net=chain, expected=False):
                    cases.append(bytes([mode])+len(blob).to_bytes(2,"little")+blob+bytes([kind])
                                 +net.to_bytes(4,"little")+account+asset+bytes([expected]))
                case(wire, expected=op!=0)
                for other in (1, 2, 3):
                    if other != op:
                        case(wire, kind=other)
                case(wire, asset=bytes(16))
                case(wire,account=bytes(32),expected=not exact and op!=0)
                case(wire,net=65536,expected=not exact and op!=0)
                for end in range(len(wire)):
                    case(wire[:end])
                case(wire+b"\x00")
                if op:
                    for i in range(len(wire)):
                        mutated=bytearray(wire)
                        mutated[i]^=1
                        case(mutated)
        wire=b"".join(cases)+b"\x00"
        (root/"src").mkdir()
        (root/"src/main.mkt").write_bytes((HERE/"driver.mkt").read_bytes())
        lib=HERE.parent
        manifest='[package]\nname="grants"\nversion="0.1.0"\nedition="2027"\n[toolchain]\nmakoto="0.1.0"\n[capabilities]\nio=true\n[dependencies]\n'
        for name,path in (("iroha_executor_data_model",lib),("norito",lib.parent/"norito"),("iroha_data_model",lib.parent/"iroha_data_model")):
            manifest+=f'{name}={{path={json.dumps(os.path.relpath(path,root))}}}\n'
        (root/"Kamotsu.toml").write_text(manifest)
        subprocess.run([args.kamotsu,"--package",root,"build"],check=True)
        tested=subprocess.run([root/"target/debug/grants"],input=wire,capture_output=True)
        if tested.returncode:
            raise AssertionError(f"mismatch at case {tested.stdout.decode().strip()}")
        print(f"{len(cases)} canonical, substituted and malformed direct/role permission token cases agreed.")
if __name__=="__main__":
    main()
