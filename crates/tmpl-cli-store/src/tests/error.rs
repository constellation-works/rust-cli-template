use crate::Error;

#[test]
fn unsettled_migration_keeps_its_own_code_across_the_store_boundary() {
    let source = cw_sqlite::Error::Unsettled {
        path: "store.db".into(),
        low: 1,
        high: 2,
        supported: 1,
    };
    let error = cw_base::Error::from(Error::from(source));
    assert_eq!(error.code(), "store_unsettled");
    assert_eq!(error.kind(), cw_base::Kind::Incompatible);
}
