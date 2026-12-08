//! Emit the exact compact Norito bytes of the native executor's ordinary supply permissions.
use iroha_data_model::{
    account::address::set_chain_discriminant,
    asset::AssetBalanceScope,
    permission::{Permission, Permissions},
    prelude::{AccountId, AssetDefinitionId, AssetId, PublicKey},
};
use iroha_executor_data_model::permission::asset::{
    CanBurnAsset, CanBurnAssetWithDefinition, CanMintAssetToAccount, CanMintAssetWithDefinition,
    CanTransferAsset, CanTransferAssetWithDefinition,
};
use norito::core::WireLayout;

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let pubkey: PublicKey =
        "ed0120E99797F772BB97C95BF9CB081987DCC826EFFC80511B521371100D589D3BDCA7".parse()?;
    let holder = AccountId::new(pubkey.clone());
    let asset: AssetDefinitionId = "7jaUwtjho8A4e9VxyrpYq92Nqpfz".parse()?;
    for chain in [753, 369] {
        set_chain_discriminant(chain);
        let global = AssetId::new(asset.clone(), holder.clone());
        let local = AssetId::with_scope(
            asset.clone(),
            holder.clone(),
            AssetBalanceScope::Dataspace(7u64.into()),
        );
        let rows: Vec<(u8, Permission)> = vec![
            (
                1,
                CanMintAssetWithDefinition {
                    asset_definition: asset.clone(),
                }
                .into(),
            ),
            (
                1,
                CanMintAssetToAccount {
                    asset_definition: asset.clone(),
                    account: holder.clone(),
                }
                .into(),
            ),
            (
                2,
                CanBurnAssetWithDefinition {
                    asset_definition: asset.clone(),
                }
                .into(),
            ),
            (
                2,
                CanBurnAsset {
                    asset: global.clone(),
                }
                .into(),
            ),
            (3, CanTransferAsset { asset: global }.into()),
            (
                3,
                CanTransferAssetWithDefinition {
                    asset_definition: asset.clone(),
                }
                .into(),
            ),
            (
                0,
                CanTransferAsset {
                    asset: local.clone(),
                }
                .into(),
            ),
            (
                0,
                CanBurnAsset {
                    asset: local.clone(),
                }
                .into(),
            ),
        ];
        for (mode, p) in &rows {
            let wire = norito::codec::encode_bare_with_layout(p, WireLayout::Compact)?;
            let set: Permissions = [p.clone()].into_iter().collect();
            let all = norito::codec::encode_bare_with_layout(&set, WireLayout::Compact)?;
            println!(
                "{mode} {chain} {} {} {} {}",
                hex(pubkey.to_bytes().1),
                hex(&asset.aid_bytes()),
                hex(&wire),
                hex(&all)
            );
            eprintln!("{} {}", p.name(), p.payload());
        }
    }
    Ok(())
}
