"""Daily data refresh: the same update as the app's "Update data" button, without the button.

Run by .github/workflows/daily-update.yml every morning, or by hand:

    python scripts/python/daily_update.py            # practice run: does everything, then undoes it
    python scripts/python/daily_update.py --save     # real run: keeps the changes

Settings come from the environment (GitHub secrets there, .env locally):
PGHOST / PGPORT / PGDATABASE, PGADMIN_USER / PGADMIN_PASSWORD (write access),
SYMPLICITY_INSTANCE / SYMPLICITY_API_TOKEN. Prints counts only.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
import updater  # noqa: E402


def main() -> int:
    save = "--save" in sys.argv[1:]
    missing = [k for k, ok in updater.is_configured().items() if not ok]
    if missing:
        print("Not set up:", ", ".join(missing))
        return 1
    t0 = time.time()
    try:
        res = updater.run_update(dry_run=not save, progress=print)
    except updater.UpdateError as e:
        print("Update failed, nothing was changed:", e)
        return 1
    print()
    print("SAVED" if save else "PRACTICE RUN (nothing kept)", f"in {time.time() - t0:.0f} s")
    print(f"  report re-run today:   {'yes' if res['report_rerun'] else 'no, used its last run: ' + res['report_last_run']}")
    print(f"  appointments in report {res['report_rows']:,}")
    print(f"  new / changed          {res['appointments_new']:,} / {res['appointments_changed']:,}")
    print(f"  no matching student    {res['appointments_rejected']:,}")
    print(f"  new students           {res['students_new']:,}")
    print(f"  appointments in db     {res['engagements_before']:,} -> {res['engagements_after']:,}")
    print(f"  latest appointment     {res['latest_date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
