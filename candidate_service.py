"""
candidate_service.py  –  Business logic for candidate CRUD.
"""
import datetime
from models import Candidate
from storage import DataStore
from auth import Session, log_action
import ui


def create_candidate(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("CREATE NEW CANDIDATE", ui.THEME_ADMIN)

    fullname = ui.prompt("Full Name")
    if not fullname:
        ui.error("Name cannot be empty."); ui.pause(); return

    nationalid = ui.prompt("National ID")
    if not nationalid:
        ui.error("National ID cannot be empty."); ui.pause(); return
    if any(c.nationalid == nationalid for c in ds.candidates.values()):
        ui.error("A candidate with this National ID already exists."); ui.pause(); return

    dobstr = ui.prompt("Date of Birth (YYYY-MM-DD)")
    try:
        dob = datetime.datetime.strptime(dobstr, "%Y-%m-%d")
        age = (datetime.datetime.now() - dob).days // 365
    except ValueError:
        ui.error("Invalid date format."); ui.pause(); return
    if age < Candidate.MIN_AGE:
        ui.error(f"Candidate must be at least {Candidate.MIN_AGE} years old."); ui.pause(); return
    if age > Candidate.MAX_AGE:
        ui.error(f"Candidate must not be older than {Candidate.MAX_AGE}."); ui.pause(); return

    gender = ui.prompt("Gender (M/F/Other)").upper()

    ui.subheader("Education Levels", ui.THEME_ADMIN_ACCENT)
    for i, lvl in enumerate(Candidate.VALID_EDUCATION, 1):
        print(f"  {ui.THEME_ADMIN}{i}.{ui.RESET} {lvl}")
    try:
        edu_choice = int(ui.prompt("Select education level"))
        if not (1 <= edu_choice <= len(Candidate.VALID_EDUCATION)):
            ui.error("Invalid choice."); ui.pause(); return
        education = Candidate.VALID_EDUCATION[edu_choice - 1]
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return

    party       = ui.prompt("Political Party/Affiliation")
    manifesto   = ui.prompt("Brief Manifesto/Bio")
    address     = ui.prompt("Address")
    phone       = ui.prompt("Phone")
    email       = ui.prompt("Email")

    criminal = ui.prompt("Has Criminal Record? (yes/no)").lower()
    if criminal == "yes":
        ui.error("Candidates with criminal records are not eligible.")
        log_action(ds, "CANDIDATE_REJECTED", session.current_user.username,
                   f"Candidate {fullname} rejected - criminal record")
        ui.pause(); return

    exp_str = ui.prompt("Years of Public Service/Political Experience")
    try:
        years_exp = int(exp_str)
    except ValueError:
        years_exp = 0

    cid = ds.candidate_id_counter
    c = Candidate(
        id=cid, fullname=fullname, nationalid=nationalid,
        dateofbirth=dobstr, age=age, gender=gender,
        education=education, party=party, manifesto=manifesto,
        address=address, phone=phone, email=email,
        years_experience=years_exp,
        created_by=session.current_user.username
    )
    ds.candidates[cid] = c
    ds.candidate_id_counter += 1
    ds.save()
    log_action(ds, "CREATE_CANDIDATE", session.current_user.username,
               f"Created candidate {fullname} ID {cid}")
    ui.success(f"Candidate {fullname} created successfully! ID {cid}")
    ui.pause()


def view_all_candidates(ds: DataStore):
    ui.clear_screen()
    ui.header("ALL CANDIDATES", ui.THEME_ADMIN)
    if not ds.candidates:
        ui.info("No candidates found."); ui.pause(); return

    ui.table_header(f"{'ID':<5} {'Name':<25} {'Party':<20} {'Age':<5} {'Education':<20} {'Status':<10}", ui.THEME_ADMIN)
    ui.table_divider(85, ui.THEME_ADMIN)
    for c in ds.candidates.values():
        badge = ui.status_badge("Active", True) if c.is_active else ui.status_badge("Inactive", False)
        print(f"  {c.id:<5} {c.fullname:<25} {c.party:<20} {c.age:<5} {c.education:<20} {badge}")
    print(f"  {ui.DIM}Total Candidates: {len(ds.candidates)}{ui.RESET}")
    ui.pause()


def update_candidate(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("UPDATE CANDIDATE", ui.THEME_ADMIN)
    if not ds.candidates:
        ui.info("No candidates found."); ui.pause(); return
    for cid, c in ds.candidates.items():
        print(f"  {ui.THEME_ADMIN}{cid}.{ui.RESET} {c.fullname} {ui.DIM}{c.party}{ui.RESET}")
    try:
        cid = int(ui.prompt("Candidate ID to update"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if cid not in ds.candidates:
        ui.error("Candidate not found."); ui.pause(); return
    c = ds.candidates[cid]
    ui.info("Press Enter to keep current value")

    v = ui.prompt(f"Full Name [{c.fullname}]"); c.fullname = v or c.fullname
    v = ui.prompt(f"Party [{c.party}]");       c.party = v or c.party
    v = ui.prompt(f"Manifesto [{c.manifesto[:50]}...]"); c.manifesto = v or c.manifesto
    v = ui.prompt(f"Phone [{c.phone}]");       c.phone = v or c.phone
    v = ui.prompt(f"Email [{c.email}]");       c.email = v or c.email
    v = ui.prompt(f"Address [{c.address}]");   c.address = v or c.address
    v = ui.prompt(f"Years Experience [{c.years_experience}]")
    if v:
        try: c.years_experience = int(v)
        except ValueError: ui.warning("Invalid number, keeping old value.")

    ds.save()
    log_action(ds, "UPDATE_CANDIDATE", session.current_user.username,
               f"Updated candidate {c.fullname} ID {cid}")
    ui.success(f"Candidate {c.fullname} updated successfully!")
    ui.pause()


def delete_candidate(ds: DataStore, session: Session):
    ui.clear_screen()
    ui.header("DELETE CANDIDATE", ui.THEME_ADMIN)
    if not ds.candidates:
        ui.info("No candidates found."); ui.pause(); return
    for cid, c in ds.candidates.items():
        badge = ui.status_badge("Active", True) if c.is_active else ui.status_badge("Inactive", False)
        print(f"  {ui.THEME_ADMIN}{cid}.{ui.RESET} {c.fullname} {badge}")
    try:
        cid = int(ui.prompt("Candidate ID to delete"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if cid not in ds.candidates:
        ui.error("Candidate not found."); ui.pause(); return
    for poll in ds.polls.values():
        if poll.status == "open":
            for pos in poll.positions:
                if cid in pos.get("candidateids", []):
                    ui.error(f"Cannot delete - candidate is in active poll {poll.title}")
                    ui.pause(); return
    confirm = ui.prompt(f"Are you sure you want to delete {ds.candidates[cid].fullname}? (yes/no)").lower()
    if confirm == "yes":
        name = ds.candidates[cid].fullname
        ds.candidates[cid].is_active = False
        ds.save()
        log_action(ds, "DELETE_CANDIDATE", session.current_user.username,
                   f"Deactivated candidate {name} ID {cid}")
        ui.success(f"Candidate {name} has been deactivated.")
    else:
        ui.info("Deletion cancelled.")
    ui.pause()


def search_candidates(ds: DataStore):
    ui.clear_screen()
    ui.header("SEARCH CANDIDATES", ui.THEME_ADMIN)
    ui.menu_item(1, "Name", ui.THEME_ADMIN)
    ui.menu_item(2, "Party", ui.THEME_ADMIN)
    ui.menu_item(3, "Education Level", ui.THEME_ADMIN)
    ui.menu_item(4, "Age Range", ui.THEME_ADMIN)
    choice = ui.prompt("")
    results = []
    if choice == "1":
        term = ui.prompt("Enter name to search").lower()
        results = [c for c in ds.candidates.values() if term in c.fullname.lower()]
    elif choice == "2":
        term = ui.prompt("Enter party name").lower()
        results = [c for c in ds.candidates.values() if term in c.party.lower()]
    elif choice == "3":
        for i, lvl in enumerate(Candidate.VALID_EDUCATION, 1):
            print(f"  {ui.THEME_ADMIN}{i}.{ui.RESET} {lvl}")
        try:
            ec = int(ui.prompt("Select"))
            edu = Candidate.VALID_EDUCATION[ec - 1]
            results = [c for c in ds.candidates.values() if c.education == edu]
        except (ValueError, IndexError):
            ui.error("Invalid choice."); ui.pause(); return
    elif choice == "4":
        try:
            minage = int(ui.prompt("Min age")); maxage = int(ui.prompt("Max age"))
            results = [c for c in ds.candidates.values() if minage <= c.age <= maxage]
        except ValueError:
            ui.error("Invalid input."); ui.pause(); return
    else:
        ui.error("Invalid choice."); ui.pause(); return

    if not results:
        ui.info("No candidates found matching your criteria.")
    else:
        print(f"  {ui.BOLD}Found {len(results)} candidates{ui.RESET}")
        ui.table_header(f"{'ID':<5} {'Name':<25} {'Party':<20} {'Age':<5} {'Education':<20}", ui.THEME_ADMIN)
        ui.table_divider(75, ui.THEME_ADMIN)
        for c in results:
            print(f"  {c.id:<5} {c.fullname:<25} {c.party:<20} {c.age:<5} {c.education:<20}")
    ui.pause()
