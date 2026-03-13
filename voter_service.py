"""
voter_service.py  –  Admin-side voter management + voter ballot casting.
"""
import datetime, hashlib
from models import Vote
from storage import DataStore
from auth import Session, log_action
import ui


# ─── Admin voter management ──────────────────────────────────────────────────

def view_all_voters(ds: DataStore):
    ui.clear_screen(); ui.header("ALL REGISTERED VOTERS", ui.THEME_ADMIN)
    if not ds.voters: ui.info("No voters registered."); ui.pause(); return
    ui.table_header(f"{'ID':<5} {'Name':<25} {'Card Number':<15} {'Stn':<6} {'Verified':<10} {'Active':<8}", ui.THEME_ADMIN)
    ui.table_divider(70, ui.THEME_ADMIN)
    for v in ds.voters.values():
        verified = ui.status_badge("Yes", True) if v.is_verified  else ui.status_badge("No", False)
        active   = ui.status_badge("Yes", True) if v.is_active    else ui.status_badge("No", False)
        print(f"  {v.id:<5} {v.fullname:<25} {v.voter_card_number:<15} {v.station_id:<6} {verified:<19} {active}")
    vc = sum(1 for v in ds.voters.values() if v.is_verified)
    uv = len(ds.voters) - vc
    print(f"  {ui.DIM}Total: {len(ds.voters)}  Verified: {vc}  Unverified: {uv}{ui.RESET}")
    ui.pause()


def verify_voter(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("VERIFY VOTER", ui.THEME_ADMIN)
    unverified = {vid: v for vid, v in ds.voters.items() if not v.is_verified}
    if not unverified: ui.info("No unverified voters."); ui.pause(); return
    ui.subheader("Unverified Voters", ui.THEME_ADMIN_ACCENT)
    for vid, v in unverified.items():
        print(f"  {ui.THEME_ADMIN}{vid}.{ui.RESET} {v.fullname} {ui.DIM}NID: {v.nationalid}  Card: {v.voter_card_number}{ui.RESET}")
    ui.menu_item(1, "Verify a single voter", ui.THEME_ADMIN)
    ui.menu_item(2, "Verify all pending voters", ui.THEME_ADMIN)
    choice = ui.prompt("")
    if choice == "1":
        try:
            vid = int(ui.prompt("Enter Voter ID"))
        except ValueError:
            ui.error("Invalid input."); ui.pause(); return
        if vid not in ds.voters: ui.error("Voter not found."); ui.pause(); return
        if ds.voters[vid].is_verified: ui.info("Already verified."); ui.pause(); return
        ds.voters[vid].is_verified = True
        ds.save()
        log_action(ds, "VERIFY_VOTER", session.current_user.username,
                   f"Verified voter {ds.voters[vid].fullname}")
        ui.success(f"Voter {ds.voters[vid].fullname} verified!")
    elif choice == "2":
        count = 0
        for vid in unverified:
            ds.voters[vid].is_verified = True; count += 1
        ds.save()
        log_action(ds, "VERIFY_ALL_VOTERS", session.current_user.username,
                   f"Verified {count} voters")
        ui.success(f"{count} voters verified!")
    ui.pause()


def deactivate_voter(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("DEACTIVATE VOTER", ui.THEME_ADMIN)
    if not ds.voters: ui.info("No voters found."); ui.pause(); return
    try:
        vid = int(ui.prompt("Enter Voter ID to deactivate"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if vid not in ds.voters: ui.error("Voter not found."); ui.pause(); return
    if not ds.voters[vid].is_active: ui.info("Already deactivated."); ui.pause(); return
    if ui.prompt(f"Deactivate {ds.voters[vid].fullname}? (yes/no)").lower() == "yes":
        ds.voters[vid].is_active = False
        ds.save()
        log_action(ds, "DEACTIVATE_VOTER", session.current_user.username,
                   f"Deactivated voter {ds.voters[vid].fullname}")
        ui.success("Voter deactivated.")
    ui.pause()


def search_voters(ds: DataStore):
    ui.clear_screen(); ui.header("SEARCH VOTERS", ui.THEME_ADMIN)
    ui.menu_item(1, "Name", ui.THEME_ADMIN); ui.menu_item(2, "Voter Card Number", ui.THEME_ADMIN)
    ui.menu_item(3, "National ID", ui.THEME_ADMIN); ui.menu_item(4, "Station", ui.THEME_ADMIN)
    choice = ui.prompt(""); results = []
    if choice == "1":
        term = ui.prompt("Name").lower()
        results = [v for v in ds.voters.values() if term in v.fullname.lower()]
    elif choice == "2":
        term = ui.prompt("Card Number")
        results = [v for v in ds.voters.values() if term == v.voter_card_number]
    elif choice == "3":
        term = ui.prompt("National ID")
        results = [v for v in ds.voters.values() if term == v.nationalid]
    elif choice == "4":
        try:
            sid = int(ui.prompt("Station ID"))
            results = [v for v in ds.voters.values() if v.station_id == sid]
        except ValueError:
            ui.error("Invalid input."); ui.pause(); return
    else:
        ui.error("Invalid choice."); ui.pause(); return
    if not results:
        ui.info("No voters found.")
    else:
        print(f"  {ui.BOLD}Found {len(results)} voters{ui.RESET}")
        for v in results:
            badge = ui.status_badge("Verified", True) if v.is_verified else ui.status_badge("Unverified", False)
            print(f"  {ui.THEME_ADMIN}ID {v.id}{ui.RESET} {v.fullname} {ui.DIM}Card: {v.voter_card_number}{ui.RESET} {badge}")
    ui.pause()


# ─── Voter ballot ────────────────────────────────────────────────────────────

def view_open_polls(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("OPEN POLLS", ui.THEME_VOTER)
    open_polls = {pid: p for pid, p in ds.polls.items() if p.status == "open"}
    if not open_polls: ui.info("No open polls at this time."); ui.pause(); return
    voter = session.current_user
    for pid, poll in open_polls.items():
        voted = pid in voter.has_voted_in
        vs = f" {ui.GREEN}[VOTED]{ui.RESET}" if voted else f" {ui.YELLOW}[NOT YET VOTED]{ui.RESET}"
        print(f"  {ui.BOLD}{ui.THEME_VOTER}Poll {poll.id}: {poll.title}{ui.RESET}{vs}")
        print(f"  {ui.DIM}Type:{ui.RESET} {poll.election_type}  {ui.DIM}Period:{ui.RESET} {poll.start_date} to {poll.end_date}")
        for pos in poll.positions:
            print(f"    {ui.THEME_VOTER_ACCENT}▸{ui.RESET} {ui.BOLD}{pos['positiontitle']}{ui.RESET}")
            for ccid in pos["candidateids"]:
                if ccid in ds.candidates:
                    c = ds.candidates[ccid]
                    print(f"      {ui.DIM}{c.fullname} {c.party} Age {c.age} Edu {c.education}{ui.RESET}")
    ui.pause()


def cast_vote(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("CAST YOUR VOTE", ui.THEME_VOTER)
    voter = session.current_user
    available = {pid: p for pid, p in ds.polls.items()
                 if p.status == "open"
                 and pid not in voter.has_voted_in
                 and voter.station_id in p.station_ids}
    if not available: ui.info("No available polls to vote in."); ui.pause(); return
    ui.subheader("Available Polls", ui.THEME_VOTER_ACCENT)
    for pid, poll in available.items():
        print(f"  {ui.THEME_VOTER}{pid}.{ui.RESET} {poll.title} {ui.DIM}{poll.election_type}{ui.RESET}")
    try:
        pid = int(ui.prompt("Poll ID to vote"))
    except ValueError:
        ui.error("Invalid input."); ui.pause(); return
    if pid not in available: ui.error("Invalid poll selection."); ui.pause(); return
    poll = ds.polls[pid]
    print(); ui.header(f"Voting: {poll.title}", ui.THEME_VOTER)
    ui.info("Please select ONE candidate for each position.")
    my_votes = []
    for pos in poll.positions:
        ui.subheader(pos["positiontitle"], ui.THEME_VOTER_ACCENT)
        if not pos["candidateids"]: ui.info("No candidates for this position."); continue
        for idx, ccid in enumerate(pos["candidateids"], 1):
            if ccid in ds.candidates:
                c = ds.candidates[ccid]
                print(f"  {ui.THEME_VOTER}{ui.BOLD}{idx}.{ui.RESET} {c.fullname} {ui.DIM}{c.party}{ui.RESET}")
                print(f"    {ui.DIM}Age {c.age}  Edu {c.education}  Exp {c.years_experience} yrs{ui.RESET}")
                if c.manifesto:
                    print(f"    {ui.ITALIC}{ui.DIM}{c.manifesto[:80]}...{ui.RESET}")
        print(f"  {ui.GRAY}{ui.BOLD}0.{ui.RESET} {ui.GRAY}Abstain / Skip{ui.RESET}")
        try:
            vote_choice = int(ui.prompt(f"Choice for {pos['positiontitle']}"))
        except ValueError:
            ui.warning("Invalid input. Marking as abstain."); vote_choice = 0
        if vote_choice == 0:
            my_votes.append({"positionid": pos["positionid"], "positiontitle": pos["positiontitle"],
                             "candidateid": None, "abstained": True})
        elif 1 <= vote_choice <= len(pos["candidateids"]):
            selected_cid = pos["candidateids"][vote_choice - 1]
            my_votes.append({"positionid": pos["positionid"], "positiontitle": pos["positiontitle"],
                             "candidateid": selected_cid,
                             "candidatename": ds.candidates[selected_cid].fullname,
                             "abstained": False})
        else:
            ui.warning("Invalid choice. Marking as abstain.")
            my_votes.append({"positionid": pos["positionid"], "positiontitle": pos["positiontitle"],
                             "candidateid": None, "abstained": True})

    ui.subheader("VOTE SUMMARY", ui.BRIGHT_WHITE)
    for mv in my_votes:
        if mv["abstained"]:
            print(f"  {mv['positiontitle']}: {ui.GRAY}ABSTAINED{ui.RESET}")
        else:
            print(f"  {mv['positiontitle']}: {ui.BRIGHT_GREEN}{ui.BOLD}{mv['candidatename']}{ui.RESET}")
    print()
    if ui.prompt("Confirm your votes? This cannot be undone. (yes/no)").lower() != "yes":
        ui.info("Vote cancelled."); ui.pause(); return

    ts = str(datetime.datetime.now())
    vote_hash = hashlib.sha256(f"{voter.id}{pid}{ts}".encode()).hexdigest()[:16]
    for mv in my_votes:
        ds.votes.append(Vote(
            vote_id=f"{vote_hash}_{mv['positionid']}",
            poll_id=pid, position_id=mv["positionid"],
            candidate_id=mv["candidateid"],
            voter_id=voter.id, station_id=voter.station_id,
            timestamp=ts, abstained=mv["abstained"]
        ))
    voter.has_voted_in.append(pid)
    for vid, v in ds.voters.items():
        if vid == voter.id:
            v.has_voted_in.append(pid); break
    ds.polls[pid].total_votes_cast += 1
    log_action(ds, "CAST_VOTE", voter.voter_card_number, f"Voted in poll {poll.title} Hash {vote_hash}")
    ds.save()
    ui.success("Your vote has been recorded successfully!")
    print(f"  {ui.DIM}Vote Reference:{ui.RESET} {ui.BRIGHT_YELLOW}{vote_hash}{ui.RESET}")
    print(f"  {ui.BRIGHT_CYAN}Thank you for participating in the democratic process!{ui.RESET}")
    ui.pause()


def view_voting_history(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("MY VOTING HISTORY", ui.THEME_VOTER)
    voter = session.current_user
    voted_polls = voter.has_voted_in
    if not voted_polls: ui.info("You have not voted in any polls yet."); ui.pause(); return
    print(f"  {ui.DIM}You have voted in {len(voted_polls)} poll(s){ui.RESET}")
    for pid in voted_polls:
        if pid not in ds.polls: continue
        poll = ds.polls[pid]
        sc = ui.GREEN if poll.status == "open" else ui.RED
        print(f"  {ui.BOLD}{ui.THEME_VOTER}Poll {pid}: {poll.title}{ui.RESET}")
        print(f"  {ui.DIM}Type:{ui.RESET} {poll.election_type}  {ui.DIM}Status:{ui.RESET} {sc}{poll.status.upper()}{ui.RESET}")
        my_votes = [v for v in ds.votes if v.poll_id == pid and v.voter_id == voter.id]
        for vr in my_votes:
            post = next((p["positiontitle"] for p in poll.positions if p["positionid"] == vr.position_id), "Unknown")
            if vr.abstained:
                print(f"    {ui.THEME_VOTER_ACCENT}▸{ui.RESET} {post}: {ui.GRAY}ABSTAINED{ui.RESET}")
            else:
                cname = ds.candidates.get(vr.candidate_id, None)
                print(f"    {ui.THEME_VOTER_ACCENT}▸{ui.RESET} {post}: {ui.BRIGHT_GREEN}{cname.fullname if cname else 'Unknown'}{ui.RESET}")
    ui.pause()


def view_closed_poll_results(ds: DataStore):
    ui.clear_screen(); ui.header("ELECTION RESULTS", ui.THEME_VOTER)
    closed = {pid: p for pid, p in ds.polls.items() if p.status == "closed"}
    if not closed: ui.info("No closed polls with results."); ui.pause(); return
    for pid, poll in closed.items():
        print(f"  {ui.BOLD}{ui.THEME_VOTER}{poll.title}{ui.RESET}")
        print(f"  {ui.DIM}Type:{ui.RESET} {poll.election_type}  {ui.DIM}Votes:{ui.RESET} {poll.total_votes_cast}")
        for pos in poll.positions:
            ui.subheader(pos["positiontitle"], ui.THEME_VOTER_ACCENT)
            vote_counts = {}; abstain = 0
            for v in ds.votes:
                if v.poll_id == pid and v.position_id == pos["positionid"]:
                    if v.abstained: abstain += 1
                    else: vote_counts[v.candidate_id] = vote_counts.get(v.candidate_id, 0) + 1
            total = sum(vote_counts.values()) + abstain
            for rank, (cid, count) in enumerate(sorted(vote_counts.items(), key=lambda x: x[1], reverse=True), 1):
                cand = ds.candidates.get(cid)
                pct  = count / total * 100 if total else 0
                bar  = f"{ui.THEME_VOTER}{'█' * int(pct / 2)}{ui.GRAY}{'░' * (50 - int(pct / 2))}{ui.RESET}"
                winner = f" {ui.BG_GREEN}{ui.BLACK}{ui.BOLD} WINNER {ui.RESET}" if rank <= pos["maxwinners"] else ""
                print(f"  {ui.BOLD}{rank}. {cand.fullname if cand else '?'}{ui.RESET} {ui.DIM}{cand.party if cand else '?'}{ui.RESET}")
                print(f"  {bar} {ui.BOLD}{count}{ui.RESET} {pct:.1f}%{winner}")
            if abstain:
                pct = abstain / total * 100 if total else 0
                print(f"  {ui.GRAY}Abstained: {abstain} ({pct:.1f}%){ui.RESET}")
    ui.pause()


def view_voter_profile(ds: DataStore, session: Session):
    ui.clear_screen(); ui.header("MY PROFILE", ui.THEME_VOTER)
    v = session.current_user
    sname = ds.stations.get(v.station_id, None)
    station_name = sname.name if sname else "Unknown"
    details = [
        ("Name", v.fullname), ("National ID", v.nationalid),
        ("Voter Card", f"{ui.BRIGHT_YELLOW}{v.voter_card_number}{ui.RESET}"),
        ("Date of Birth", v.dateofbirth), ("Age", v.age), ("Gender", v.gender),
        ("Address", v.address), ("Phone", v.phone), ("Email", v.email),
        ("Station", station_name),
        ("Verified", ui.status_badge("Yes", True) if v.is_verified else ui.status_badge("No", False)),
        ("Registered", v.registered_at),
        ("Polls Voted", len(v.has_voted_in)),
    ]
    for label, value in details:
        print(f"  {ui.THEME_VOTER}{label:<16}{ui.RESET} {value}")
    ui.pause()


def change_voter_password(ds: DataStore, session: Session):
    from models import hash_password
    ui.clear_screen(); ui.header("CHANGE PASSWORD", ui.THEME_VOTER)
    voter = session.current_user
    old_pass = ui.masked_input("Current Password").strip()
    if hash_password(old_pass) != voter.password:
        ui.error("Incorrect current password."); ui.pause(); return
    new_pass = ui.masked_input("New Password").strip()
    if len(new_pass) < 6:
        ui.error("Password must be at least 6 characters."); ui.pause(); return
    confirm = ui.masked_input("Confirm New Password").strip()
    if new_pass != confirm:
        ui.error("Passwords do not match."); ui.pause(); return
    hashed = hash_password(new_pass)
    voter.password = hashed
    for vid, v in ds.voters.items():
        if vid == voter.id:
            v.password = hashed; break
    log_action(ds, "CHANGE_PASSWORD", voter.voter_card_number, "Password changed")
    ds.save(); ui.success("Password changed successfully!"); ui.pause()
