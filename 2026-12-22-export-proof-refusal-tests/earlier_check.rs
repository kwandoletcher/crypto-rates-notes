
/// Evidence only, not part of the pull request. Nine clauses of `verify_receipt_witness` repeat a
/// check that has already run, so breaking what one of them reads gives the earlier check's message.
/// The eight route clauses are covered by `route.validate()`, which runs before the route state hash
/// check, so the receipt does not need to match the changed route.
mod earlier_check {
    use super::*;

    fn witness() -> PftlUniswapReceiptProofWitnessV1 {
        let crate::v2::ExportProofInput::Receipt { witness, .. } = serde_json::from_str(
            include_str!("../../../programs/pftl-uniswap-receipt-v2/fixtures/export.json"),
        )
        .unwrap() else {
            unreachable!()
        };
        *witness
    }

    fn refused(message: &str, change: fn(&mut PftlUniswapReceiptProofWitnessV1)) {
        let mut w = witness();
        verify_pftl_uniswap_receipt_witness_v2(&w).expect("the unchanged witness");
        change(&mut w);
        assert_eq!(verify_pftl_uniswap_receipt_witness_v2(&w).unwrap_err(), message);
    }

    #[test]
    fn l290_receipt_root() {
        refused("consensus-v2 commit does not exactly bind block header", |w| {
            w.block.header.pftl_uniswap_receipt_root = Some("ab".repeat(48));
        });
    }

    #[test]
    fn l326_route_schema_version() {
        refused("pftl_uniswap_route_v2 schema version must be 2 and route epoch must be nonzero", |w| {
            w.route_state_after.v2.as_mut().unwrap().route_schema_version = 1;
        });
    }

    #[test]
    fn l327_outbound_class() {
        refused("pftl_uniswap_route_v2 requires TRUSTLESS_FINALITY outbound and BFT_CHECKPOINT return verification", |w| {
            w.route_state_after.v2.as_mut().unwrap().outbound_verification_class = "BFT_CHECKPOINT".into();
        });
    }

    #[test]
    fn l328_return_class() {
        refused("pftl_uniswap_route_v2 requires TRUSTLESS_FINALITY outbound and BFT_CHECKPOINT return verification", |w| {
            w.route_state_after.v2.as_mut().unwrap().return_verification_class = "TRUSTLESS_FINALITY".into();
        });
    }

    #[test]
    fn l340_issue_below_nav() {
        refused("pftl_uniswap_primary_policy issue must be at or above NAV and redemption must be in (0, NAV]", |w| {
            let policy = &mut w.route_state_after.v2.as_mut().unwrap().primary_market_policy;
            policy.issue_multiplier_bps = PFTL_UNISWAP_BPS_DENOMINATOR - 1;
            policy.policy_hash = policy.computed_hash();
        });
    }

    #[test]
    fn l341_redeem_above_nav() {
        refused("pftl_uniswap_primary_policy issue must be at or above NAV and redemption must be in (0, NAV]", |w| {
            let policy = &mut w.route_state_after.v2.as_mut().unwrap().primary_market_policy;
            policy.redeem_multiplier_bps = PFTL_UNISWAP_BPS_DENOMINATOR + 1;
            policy.policy_hash = policy.computed_hash();
        });
    }

    #[test]
    fn l342_redeem_zero() {
        refused("pftl_uniswap_primary_policy issue must be at or above NAV and redemption must be in (0, NAV]", |w| {
            let policy = &mut w.route_state_after.v2.as_mut().unwrap().primary_market_policy;
            policy.redeem_multiplier_bps = 0;
            policy.policy_hash = policy.computed_hash();
        });
    }

    #[test]
    fn l343_issue_spread() {
        refused("pftl_uniswap_primary_policy spread exceeds the protocol guardrail", |w| {
            let policy = &mut w.route_state_after.v2.as_mut().unwrap().primary_market_policy;
            policy.issue_multiplier_bps =
                PFTL_UNISWAP_BPS_DENOMINATOR + PFTL_UNISWAP_MAX_PRIMARY_SPREAD_BPS + 1;
            policy.policy_hash = policy.computed_hash();
        });
    }

    #[test]
    fn l345_redeem_spread() {
        refused("pftl_uniswap_primary_policy spread exceeds the protocol guardrail", |w| {
            let policy = &mut w.route_state_after.v2.as_mut().unwrap().primary_market_policy;
            policy.redeem_multiplier_bps =
                PFTL_UNISWAP_BPS_DENOMINATOR - PFTL_UNISWAP_MAX_PRIMARY_SPREAD_BPS - 1;
            policy.policy_hash = policy.computed_hash();
        });
    }
}
