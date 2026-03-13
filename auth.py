"""
auth.py  –  Authentication & session management.
"""
import datetime
from models import Voter, hash_password, generate_voter_card
from storage import DataStore
import ui


class Session:
    def __init__(self):
        self.current_user = None
        self.current_role: str = ""

    def clear(self):
        self.current_user = None
        self.current_role = ""

    @property
    def is_admin(self):
        return self.current_role not in ("voter", "")

    @property
    def is_super_admin(self):
        return self.current_role == "superadmin"


def log_action(ds: DataStore, action, user, details):
    ds.audit_log.append({
        "timestamp": str(datetime.datetime.now()),
        "action":    action,
        "user":      user,
        "details":   details,
    })


def login(ds: DataStore, session: Session) -> bool:
    ui.clear_screen()
    ui.header("E-VOTING SYSTEM", ui.THEME_LOGIN)
    ui.menu_item(1, "Login as Admin", ui.THEME_LOGIN)
    ui.menu_item(2, "Login as Voter", ui.THEME_LOGIN)
    ui.menu_item(3, "Register as Voter", ui.THEME_LOGIN)
    ui.menu_item(4, "Exit", ui.THEME_LOGIN)
    print()
    choice = ui.prompt("Enter choice")

    if choice == "1":
        return _admin_login(ds, session)
    elif choice == "2":
        return _voter_login(ds, session)
    elif choice == "3":
        register_voter(ds)
        return False
    elif choice == "4":
        ui.info("Goodbye!")
        ds.save()
        raise SystemExit
    else:
        ui.error("Invalid choice.")
        ui.pause()
        return False


def _admin_login(ds: DataStore, session: Session) -> bool:
    ui.clear_screen()
    ui.header("ADMIN LOGIN", ui.THEME_ADMIN)
    username = ui.prompt("Username")
    password = ui.masked_input("Password").strip()
    hashed = hash_password(password)

    for admin in ds.admins.values():
        if admin.username == username and admin.password == hashed:
            if not admin.is_active:
                ui.error("This account has been deactivated.")
                log_action(ds, "LOGIN_FAILED", username, "Account deactivated")
                ui.pause(); return False
            session.current_user = admin
            session.current_role = admin.role
            log_action(ds, "LOGIN", username, "Admin login successful")
            ui.success(f"Welcome, {admin.fullname}!")
            ui.pause(); return True

    ui.error("Invalid credentials.")
    log_action(ds, "LOGIN_FAILED", username, "Invalid admin credentials")
    ui.pause(); return False


def _voter_login(ds: DataStore, session: Session) -> bool:
    ui.clear_screen()
    ui.header("VOTER LOGIN", ui.THEME_VOTER)
    voter_card = ui.prompt("Voter Card Number")
    password   = ui.masked_input("Password").strip()
    hashed = hash_password(password)

    for voter in ds.voters.values():
        if voter.voter_card_number == voter_card and voter.password == hashed:
            if not voter.is_active:
                ui.error("This voter account has been deactivated.")
                log_action(ds, "LOGIN_FAILED", voter_card, "Voter account deactivated")
                ui.pause(); return False
            if not voter.is_verified:
                ui.warning("Your voter registration has not been verified yet.")
                ui.info("Please contact an admin to verify your registration.")
                log_action(ds, "LOGIN_FAILED", voter_card, "Voter not verified")
                ui.pause(); return False
            session.current_user = voter
            session.current_role = "voter"
            log_action(ds, "LOGIN", voter_card, "Voter login successful")
            ui.success(f"Welcome, {voter.fullname}!")
            ui.pause(); return True

    ui.error("Invalid voter card number or password.")
    log_action(ds, "LOGIN_FAILED", voter_card, "Invalid voter credentials")
    ui.pause(); return False


def register_voter(ds: DataStore):
    import datetime as _dt
    ui.clear_screen()
    ui.header("VOTER REGISTRATION", ui.THEME_VOTER)

    fullname = ui.prompt("Full Name")
    if not fullname:
        ui.error("Name cannot be empty."); ui.pause(); return

    nationalid = ui.prompt("National ID Number")
    if not nationalid:
        ui.error("National ID cannot be empty."); ui.pause(); return
    if any(v.nationalid == nationalid for v in ds.voters.values()):
        ui.error("A voter with this National ID already exists."); ui.pause(); return

    dobstr = ui.prompt("Date of Birth (YYYY-MM-DD)")
    try:
        dob = _dt.datetime.strptime(dobstr, "%Y-%m-%d")
        age = (_dt.datetime.now() - dob).days // 365
        if age < Voter.MIN_AGE:
            ui.error(f"You must be at least {Voter.MIN_AGE} years old."); ui.pause(); return
    except ValueError:
        ui.error("Invalid date format."); ui.pause(); return

    gender = ui.prompt("Gender (M/F/Other)").upper()
    if gender not in ("M", "F", "OTHER"):
        ui.error("Invalid gender selection."); ui.pause(); return

    address = ui.prompt("Residential Address")
    phone   = ui.prompt("Phone Number")
    email   = ui.prompt("Email Address")

    password = ui.masked_input("Create Password").strip()
    if len(password) < 6:
        ui.error("Password must be at least 6 characters."); ui.pause(); return
    confirm = ui.masked_input("Confirm Password").strip()
    if password != confirm:
        ui.error("Passwords do not match."); ui.pause(); return

    if not ds.stations:
        ui.error("No voting stations available. Contact admin."); ui.pause(); return

    ui.subheader("Available Voting Stations", ui.THEME_VOTER)
    for sid, s in ds.stations.items():
        if s.is_active:
            print(f"  {ui.BRIGHT_BLUE}{sid}.{ui.RESET} {s.name} {ui.DIM}- {s.location}{ui.RESET}")
    try:
        station_choice = int(ui.prompt("Your voting station ID"))
        if station_choice not in ds.stations or not ds.stations[station_choice].is_active:
            ui.error("Invalid station selection."); ui.pause(); return
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return

    voter_card = generate_voter_card()
    vid = ds.voter_id_counter
    voter = Voter(
        id=vid, fullname=fullname, nationalid=nationalid,
        dateofbirth=dobstr, age=age, gender=gender,
        address=address, phone=phone, email=email,
        password=hash_password(password),
        voter_card_number=voter_card, station_id=station_choice
    )
    ds.voters[vid] = voter
    ds.voter_id_counter += 1
    ds.save()
    log_action(ds, "REGISTER", fullname, f"New voter registered with card {voter_card}")

    ui.success("Registration successful!")
    print(f"  {ui.BOLD}Your Voter Card Number: {ui.BRIGHT_YELLOW}{voter_card}{ui.RESET}")
    ui.warning("IMPORTANT: Save this number! You need it to login.")
    ui.info("Your registration is pending admin verification.")
    ui.pause()
