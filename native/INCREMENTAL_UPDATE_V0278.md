# V0.2.78 — future incremental update contract (engineering only)
## Evidence carried forward
Operator STEP 80: layout 2, 165 valid channels, no zone anomalies. Scan list group 23 has two valid-index entries, one duplicate, one out-of-range entry, one bitmap disagreement, no references to empty channels. Localization complete, cause and restoration semantics unverified. Preserve originals. Do not treat operator agreement to continue as proof of independent CHIRP acquisitions.
V0.2.77 all six CI workflows succeeded. No native bootable image or MCU/BSP evidence. No physical change.

## First flash versus subsequent releases
First RX bring-up requires exact board, startup, memory bounds, vendor-supported packaging/authorization, verified PA inhibit, protected calibration/activation regions and proven rollback on matching hardware. Successful first boot alone does not validate these. Keep bootloader and protected data untouched. Preserve factory recovery outside project. No PIN/authentication bypass.
Once the first release and its recovery are validated, freeze evidence-backed hardware profile, memory map, bootloader contract, protected region definition and codeplug schema. Version these documents by content digest. Application-only updates may reuse that validated baseline; changed contracts require full review, not silent migration. Actual image integrity, authorized signing/packaging, device readback, write bounds, regression testing and explicit release approval still apply per version. Rollback requires separately authorized recovery, not a forced downgrade.

## Offline contract
tools/native_update_contract.py tests the future metadata comparison with synthetic records, numeric version ordering and immutable baseline digests. It does not read or write firmware bytes, establish evidence authenticity, validate signatures, communicate with devices or authorize flashing. No real profile or manifest is supplied because hardware remains unverified. All output stays NO_GO. A metadata match is not a release readiness decision.
Next actual milestone remains exact-board manufacturer documentation or verified matching development hardware. Do not increment RX release numbers until a real target image exists.
