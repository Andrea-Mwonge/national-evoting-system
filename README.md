# National E-Voting System — Refactored

> **UCU BsCS Year 3 · Software Construction · Easter 2026 Semester Test**

## Project Structure

```
evoting/
├── main.py                 # Entry point — boots and loops the app
├── models.py               # Data-container classes (no I/O, no logic)
├── storage.py              # JSON persistence (load / save)
├── ui.py                   # All terminal rendering (ANSI colours, prompts)
├── auth.py                 # Login, registration, session, audit logging
├── candidate_service.py    # Candidate CRUD business logic
├── station_service.py      # Voting-station CRUD business logic
├── poll_service.py         # Position + Poll management + candidate assignment
├── voter_service.py        # Admin voter management + ballot casting
├── admin_service.py        # Admin account management + reports / statistics
└── dashboards.py           # Menu loops — routes choices to service functions
```

## Design Decisions

### 1. Modular Design
Each file has a **single, clearly defined responsibility**.  
No module is longer than ~550 lines, and each can be understood
in isolation.  Imports go in one direction: `dashboards → services → models`.

### 2. Object-Oriented Design
Every domain entity (`Candidate`, `Voter`, `Admin`, `VotingStation`,
`Position`, `Poll`, `Vote`) is a **class** with:
- `__init__` for construction
- `to_dict()` / `from_dict()` for serialisation symmetry
- Class-level constants (e.g. `Candidate.MIN_AGE`, `Admin.ROLES`)

The `DataStore` class owns all in-memory collections and exposes
`save()` / `load()`.  The `Session` class encapsulates current-user
state and exposes `is_admin` / `is_super_admin` properties.

### 3. Separation of Concerns
| Layer | Module(s) |
|-------|-----------|
| **Data / Model** | `models.py` |
| **Persistence** | `storage.py` |
| **Presentation (UI)** | `ui.py` |
| **Authentication** | `auth.py` |
| **Business Logic** | `*_service.py` |
| **Navigation** | `dashboards.py` |
| **Boot** | `main.py` |

`ui.py` has zero imports from business modules.  
Service modules never call `print()` directly — they only call helpers
in `ui.py`.  `storage.py` knows nothing about menus or logic.

### 4. Clean Code
- **Naming**: `snake_case` throughout; names are self-documenting
  (`assign_candidates`, `open_close_poll`, `view_voting_history`).
- **No magic numbers**: constants like `MIN_AGE`, `MAX_AGE`,
  `VALID_EDUCATION` live on the model class.
- **No duplication**: ANSI colour codes defined once in `ui.py` and
  imported everywhere; the `status_badge()` helper replaces repeated
  inline ternaries.
- **Short functions**: every function does exactly one thing.
- **Early returns**: validation failures `return` immediately to avoid
  deeply nested `if/else` chains.

## How to Run

```bash
cd evoting
python main.py
```

Default admin credentials: **username** `admin` · **password** `admin123`

## Original Features Preserved
- Candidate CRUD with age / education / criminal-record eligibility checks
- Voting-station management with capacity tracking
- Position + Poll lifecycle (draft → open → closed), including reopening
- Voter self-registration with voter-card generation
- Ballot casting with duplicate-vote prevention and abstain option
- Result tallying with bar charts and turnout statistics
- Role-based access: `superadmin`, `electionofficer`, `stationmanager`, `auditor`, `voter`
- Full audit log with filtering
- Station-wise results breakdown
- JSON persistence (`evotingdata.json`)
