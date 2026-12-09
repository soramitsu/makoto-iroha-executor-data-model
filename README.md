# iroha_executor_data_model

A Makoto library for the ordinary Global quantity permissions defined by Iroha's initial executor. The package reads compact Norito Permission values and Permissions sets. An independently authenticated set or role can authorize an operation within the decoded grant's scope.

| Rust permission | Makoto comparison |
| --- | --- |
| CanMintAssetWithDefinition | Mint the selected definition |
| CanMintAssetToAccount | Mint the selected definition to the selected account |
| CanBurnAssetWithDefinition | Burn the selected definition |
| CanBurnAsset | Burn the selected Global asset holding |
| CanTransferAssetWithDefinition | Transfer from any holder of the selected definition |
| CanTransferAsset | Transfer from the selected Global asset holding |

Supply a 16-byte asset definition ID, the holder's raw 32-byte Ed25519 key and the deployment's I105 address discriminator to `supply_permission::Target`. The exact-holder forms validate the encoded address, checksum and discriminator. Definition-wide grants apply to every holder. The caller authenticates the complete permission set or role and binds it to the transaction signer and predecessor State.

Use `scope` to decode a grant before checking `permits` or `issuer`. The definition owner may delegate minting, burning and definition-wide transfers. A holder may delegate burning or transferring their own holding. Naming a mint recipient gives that recipient no power to issue the grant. The caller checks inherited and direct possession of the identical token separately. Use `owner_definition` only to select the original definition row to open. It cannot establish authority.

## Checks

Place this checkout beside the `iroha_data_model` and `norito` libraries and their transitive Kamotsu dependencies. From this directory run `kamotsu test` and `kamotsu test --native`. To compare the port with the original Rust token constructors, build the Rust `iroha_executor_data_model` crate and run the native differential suite.

```sh
python3 conformance/compare.py --deps /path/to/iroha/target/debug/deps --kamotsu /path/to/kamotsu
```

The Rust oracle constructs grants at two address discriminators, including a data-space-specific burn and transfer outside the supported Global operation. The comparison also exercises substituted holders, definitions, operations, truncations and single-byte changes.

Apache License 2.0.
