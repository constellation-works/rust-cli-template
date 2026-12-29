use cw_sqlite::{Db, Step};

use crate::{Error, Store};

#[test]
fn unsettled_migration_keeps_its_own_code_across_the_store_boundary() {
    const FIRST: Step = Step::sql("SELECT 1;");
    const SECOND: Step = Step::sql("SELECT 2;");
    let dir = cw_testkit::TempRoot::new("TMPL_CLI").unwrap();
    let path = Store::open(dir.path()).path();
    // Keep the writer open so the second migration remains the last WAL
    // transaction. An older build cannot yet tell whether it is visible.
    let newer = Db::new(&path, &[FIRST, SECOND]).open_writer().unwrap();
    let older = Db::new(&path, &[FIRST]);
    let source = older.preflight().unwrap_err();
    assert!(matches!(
        source,
        cw_sqlite::Error::Unsettled {
            low: 1,
            high: 2,
            supported: 1,
            ..
        }
    ));
    let error = cw_base::Error::from(Error::from(source));
    assert_eq!(error.code(), "store_unsettled");
    assert_eq!(error.kind(), cw_base::Kind::Incompatible);
    drop(newer);
}

#[test]
fn a_rollback_journal_keeps_the_preflight_code_across_the_store_boundary() {
    let dir = cw_testkit::TempRoot::new("TMPL_CLI").unwrap();
    let store = Store::open(dir.path());
    store.write(|_| Ok(())).unwrap();
    cw_fs::create_new(&dir.path().join("store.db-journal"), b"fixture").unwrap();
    let source = Db::new(store.path(), &[]).preflight().unwrap_err();
    assert!(matches!(source, cw_sqlite::Error::RollbackJournal { .. }));
    let error = cw_base::Error::from(Error::from(source));
    assert_eq!(error.code(), "store_not_wal");
    assert_eq!(error.kind(), cw_base::Kind::Refused);
}
