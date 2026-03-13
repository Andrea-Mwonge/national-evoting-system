"""
main.py  –  Entry point. Boots the application.
"""
import time
from storage import DataStore
from auth import Session, login
from dashboards import admin_dashboard, voter_dashboard
import ui


def main():
    ds      = DataStore()
    session = Session()

    print(f"{ui.THEME_LOGIN}Loading E-Voting System...{ui.RESET}")
    ds.load()
    time.sleep(1)

    while True:
        try:
            logged_in = login(ds, session)
            if logged_in:
                if session.is_admin:
                    admin_dashboard(ds, session)
                else:
                    voter_dashboard(ds, session)
                session.clear()
        except SystemExit:
            break
        except KeyboardInterrupt:
            print()
            ui.info("Goodbye!")
            ds.save()
            break


if __name__ == "__main__":
    main()
