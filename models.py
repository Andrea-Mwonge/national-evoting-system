"""
models.py  –  Pure data-container classes (no I/O, no business logic).
"""
import datetime
import hashlib
import random
import string


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def generate_voter_card() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=12))


class Candidate:
    MIN_AGE = 25
    MAX_AGE = 75
    VALID_EDUCATION = ["Bachelors Degree", "Masters Degree", "PhD", "Doctorate"]

    def __init__(self, id, fullname, nationalid, dateofbirth, age, gender,
                 education, party, manifesto, address, phone, email,
                 years_experience=0, created_by="", created_at=None):
        self.id = id
        self.fullname = fullname
        self.nationalid = nationalid
        self.dateofbirth = dateofbirth
        self.age = age
        self.gender = gender
        self.education = education
        self.party = party
        self.manifesto = manifesto
        self.address = address
        self.phone = phone
        self.email = email
        self.years_experience = years_experience
        self.has_criminal_record = False
        self.is_active = True
        self.is_approved = True
        self.created_at = created_at or str(datetime.datetime.now())
        self.created_by = created_by

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class Voter:
    MIN_AGE = 18

    def __init__(self, id, fullname, nationalid, dateofbirth, age, gender,
                 address, phone, email, password, voter_card_number,
                 station_id, registered_at=None):
        self.id = id
        self.fullname = fullname
        self.nationalid = nationalid
        self.dateofbirth = dateofbirth
        self.age = age
        self.gender = gender
        self.address = address
        self.phone = phone
        self.email = email
        self.password = password
        self.voter_card_number = voter_card_number
        self.station_id = station_id
        self.is_verified = False
        self.is_active = True
        self.has_voted_in = []
        self.registered_at = registered_at or str(datetime.datetime.now())
        self.role = "voter"

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class Admin:
    ROLES = ["superadmin", "electionofficer", "stationmanager", "auditor"]

    def __init__(self, id, username, password, fullname, email, role, created_at=None):
        self.id = id
        self.username = username
        self.password = password
        self.fullname = fullname
        self.email = email
        self.role = role
        self.is_active = True
        self.created_at = created_at or str(datetime.datetime.now())

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class VotingStation:
    def __init__(self, id, name, location, region, capacity,
                 supervisor, contact, opening_time, closing_time, created_by=""):
        self.id = id
        self.name = name
        self.location = location
        self.region = region
        self.capacity = capacity
        self.supervisor = supervisor
        self.contact = contact
        self.opening_time = opening_time
        self.closing_time = closing_time
        self.is_active = True
        self.created_at = str(datetime.datetime.now())
        self.created_by = created_by

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class Position:
    def __init__(self, id, title, description, level, max_winners,
                 min_candidate_age=25, created_by=""):
        self.id = id
        self.title = title
        self.description = description
        self.level = level
        self.max_winners = max_winners
        self.min_candidate_age = min_candidate_age
        self.is_active = True
        self.created_at = str(datetime.datetime.now())
        self.created_by = created_by

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class Poll:
    STATUSES = ["draft", "open", "closed"]

    def __init__(self, id, title, description, election_type,
                 start_date, end_date, created_by=""):
        self.id = id
        self.title = title
        self.description = description
        self.election_type = election_type
        self.start_date = start_date
        self.end_date = end_date
        self.positions = []        # list of dicts: {positionid, positiontitle, candidateids, maxwinners}
        self.station_ids = []
        self.status = "draft"
        self.total_votes_cast = 0
        self.created_at = str(datetime.datetime.now())
        self.created_by = created_by

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj


class Vote:
    def __init__(self, vote_id, poll_id, position_id, candidate_id,
                 voter_id, station_id, timestamp, abstained=False):
        self.vote_id = vote_id
        self.poll_id = poll_id
        self.position_id = position_id
        self.candidate_id = candidate_id
        self.voter_id = voter_id
        self.station_id = station_id
        self.timestamp = timestamp
        self.abstained = abstained

    def to_dict(self):
        return self.__dict__.copy()

    @classmethod
    def from_dict(cls, d):
        obj = cls.__new__(cls)
        obj.__dict__.update(d)
        return obj
