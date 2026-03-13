"""
dashboards.py  –  Menu loops for admin and voter dashboards.
All routing lives here; no business logic.
"""
from storage import DataStore
from auth import Session, log_action
import ui
import candidate_service as cands
import station_service  as stations
import poll_service     as polls
import voter_service    as voters
import admin_service    as admins


def admin_dashboard(ds: DataStore, session: Session):
    while True:
        ui.clear_screen()
        ui.header("ADMIN DASHBOARD", ui.THEME_ADMIN)
        print(f"  {ui.THEME_ADMIN} {ui.RESET}{ui.BOLD}{session.current_user.fullname}{ui.RESET}"
              f"  {ui.DIM}Role: {session.current_user.role}{ui.RESET}")

        ui.subheader("Candidate Management", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(1, "Create Candidate", ui.THEME_ADMIN)
        ui.menu_item(2, "View All Candidates", ui.THEME_ADMIN)
        ui.menu_item(3, "Update Candidate", ui.THEME_ADMIN)
        ui.menu_item(4, "Delete Candidate", ui.THEME_ADMIN)
        ui.menu_item(5, "Search Candidates", ui.THEME_ADMIN)

        ui.subheader("Voting Station Management", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(6, "Create Voting Station", ui.THEME_ADMIN)
        ui.menu_item(7, "View All Stations", ui.THEME_ADMIN)
        ui.menu_item(8, "Update Station", ui.THEME_ADMIN)
        ui.menu_item(9, "Delete Station", ui.THEME_ADMIN)

        ui.subheader("Polls & Positions", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(10, "Create Position", ui.THEME_ADMIN)
        ui.menu_item(11, "View Positions", ui.THEME_ADMIN)
        ui.menu_item(12, "Update Position", ui.THEME_ADMIN)
        ui.menu_item(13, "Delete Position", ui.THEME_ADMIN)
        ui.menu_item(14, "Create Poll", ui.THEME_ADMIN)
        ui.menu_item(15, "View All Polls", ui.THEME_ADMIN)
        ui.menu_item(16, "Update Poll", ui.THEME_ADMIN)
        ui.menu_item(17, "Delete Poll", ui.THEME_ADMIN)
        ui.menu_item(18, "Open/Close Poll", ui.THEME_ADMIN)
        ui.menu_item(19, "Assign Candidates to Poll", ui.THEME_ADMIN)

        ui.subheader("Voter Management", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(20, "View All Voters", ui.THEME_ADMIN)
        ui.menu_item(21, "Verify Voter", ui.THEME_ADMIN)
        ui.menu_item(22, "Deactivate Voter", ui.THEME_ADMIN)
        ui.menu_item(23, "Search Voters", ui.THEME_ADMIN)

        ui.subheader("Admin Management", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(24, "Create Admin Account", ui.THEME_ADMIN)
        ui.menu_item(25, "View Admins", ui.THEME_ADMIN)
        ui.menu_item(26, "Deactivate Admin", ui.THEME_ADMIN)

        ui.subheader("Results & Reports", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(27, "View Poll Results", ui.THEME_ADMIN)
        ui.menu_item(28, "View Detailed Statistics", ui.THEME_ADMIN)
        ui.menu_item(29, "View Audit Log", ui.THEME_ADMIN)
        ui.menu_item(30, "Station-wise Results", ui.THEME_ADMIN)

        ui.subheader("System", ui.THEME_ADMIN_ACCENT)
        ui.menu_item(31, "Save Data", ui.THEME_ADMIN)
        ui.menu_item(32, "Logout", ui.THEME_ADMIN)
        print()

        choice = ui.prompt("Enter choice")
        actions = {
            "1":  lambda: cands.create_candidate(ds, session),
            "2":  lambda: cands.view_all_candidates(ds),
            "3":  lambda: cands.update_candidate(ds, session),
            "4":  lambda: cands.delete_candidate(ds, session),
            "5":  lambda: cands.search_candidates(ds),
            "6":  lambda: stations.create_station(ds, session),
            "7":  lambda: stations.view_all_stations(ds),
            "8":  lambda: stations.update_station(ds, session),
            "9":  lambda: stations.delete_station(ds, session),
            "10": lambda: polls.create_position(ds, session),
            "11": lambda: polls.view_positions(ds),
            "12": lambda: polls.update_position(ds, session),
            "13": lambda: polls.delete_position(ds, session),
            "14": lambda: polls.create_poll(ds, session),
            "15": lambda: polls.view_all_polls(ds),
            "16": lambda: polls.update_poll(ds, session),
            "17": lambda: polls.delete_poll(ds, session),
            "18": lambda: polls.open_close_poll(ds, session),
            "19": lambda: polls.assign_candidates(ds, session),
            "20": lambda: voters.view_all_voters(ds),
            "21": lambda: voters.verify_voter(ds, session),
            "22": lambda: voters.deactivate_voter(ds, session),
            "23": lambda: voters.search_voters(ds),
            "24": lambda: admins.create_admin(ds, session),
            "25": lambda: admins.view_admins(ds),
            "26": lambda: admins.deactivate_admin(ds, session),
            "27": lambda: admins.view_poll_results(ds),
            "28": lambda: admins.view_detailed_statistics(ds),
            "29": lambda: admins.view_audit_log(ds),
            "30": lambda: admins.station_wise_results(ds),
            "31": lambda: (ds.save(), ui.pause()),
        }
        if choice == "32":
            log_action(ds, "LOGOUT", session.current_user.username, "Admin logged out")
            ds.save(); break
        elif choice in actions:
            actions[choice]()
        else:
            ui.error("Invalid choice."); ui.pause()


def voter_dashboard(ds: DataStore, session: Session):
    while True:
        ui.clear_screen()
        ui.header("VOTER DASHBOARD", ui.THEME_VOTER)
        voter = session.current_user
        sname = ds.stations.get(voter.station_id, None)
        station_name = sname.name if sname else "Unknown"
        print(f"  {ui.THEME_VOTER} {ui.RESET}{ui.BOLD}{voter.fullname}{ui.RESET}")
        print(f"  {ui.DIM}Card: {voter.voter_card_number}  Station: {station_name}{ui.RESET}")
        print()
        ui.menu_item(1, "View Open Polls",          ui.THEME_VOTER)
        ui.menu_item(2, "Cast Vote",                ui.THEME_VOTER)
        ui.menu_item(3, "View My Voting History",   ui.THEME_VOTER)
        ui.menu_item(4, "View Results (Closed Polls)", ui.THEME_VOTER)
        ui.menu_item(5, "View My Profile",          ui.THEME_VOTER)
        ui.menu_item(6, "Change Password",          ui.THEME_VOTER)
        ui.menu_item(7, "Logout",                   ui.THEME_VOTER)
        print()
        choice = ui.prompt("Enter choice")
        if choice == "1":   voters.view_open_polls(ds, session)
        elif choice == "2": voters.cast_vote(ds, session)
        elif choice == "3": voters.view_voting_history(ds, session)
        elif choice == "4": voters.view_closed_poll_results(ds)
        elif choice == "5": voters.view_voter_profile(ds, session)
        elif choice == "6": voters.change_voter_password(ds, session)
        elif choice == "7":
            log_action(ds, "LOGOUT", voter.voter_card_number, "Voter logged out")
            ds.save(); break
        else:
            ui.error("Invalid choice."); ui.pause()
