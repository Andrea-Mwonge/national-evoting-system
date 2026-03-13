"""
storage.py  –  JSON persistence layer (load / save).
All file I/O lives here; nothing else touches the disk.
"""
import json
import os
from models import (Candidate, Voter, Admin, VotingStation,
                    Position, Poll, Vote, hash_password)

DATA_FILE = "evotingdata.json"


class DataStore:
    """Singleton-style container for all in-memory data."""

    def __init__(self):
        self.candidates: dict[int, Candidate] = {}
        self.candidate_id_counter = 1

        self.voters: dict[int, Voter] = {}
        self.voter_id_counter = 1

        self.admins: dict[int, Admin] = {}
        self.admin_id_counter = 1

        self.stations: dict[int, VotingStation] = {}
        self.station_id_counter = 1

        self.positions: dict[int, Position] = {}
        self.position_id_counter = 1

        self.polls: dict[int, Poll] = {}
        self.poll_id_counter = 1

        self.votes: list[Vote] = []
        self.audit_log: list[dict] = []

        # seed default super-admin
        self.admins[1] = Admin(
            id=1, username="admin",
            password=hash_password("admin123"),
            fullname="System Administrator",
            email="admin@evote.com",
            role="superadmin"
        )
        self.admin_id_counter = 2

    # ------------------------------------------------------------------ save
    def save(self):
        data = {
            "candidates":           {k: v.to_dict() for k, v in self.candidates.items()},
            "candidate_id_counter": self.candidate_id_counter,
            "voters":               {k: v.to_dict() for k, v in self.voters.items()},
            "voter_id_counter":     self.voter_id_counter,
            "admins":               {k: v.to_dict() for k, v in self.admins.items()},
            "admin_id_counter":     self.admin_id_counter,
            "stations":             {k: v.to_dict() for k, v in self.stations.items()},
            "station_id_counter":   self.station_id_counter,
            "positions":            {k: v.to_dict() for k, v in self.positions.items()},
            "position_id_counter":  self.position_id_counter,
            "polls":                {k: v.to_dict() for k, v in self.polls.items()},
            "poll_id_counter":      self.poll_id_counter,
            "votes":                [v.to_dict() for v in self.votes],
            "audit_log":            self.audit_log,
        }
        try:
            with open(DATA_FILE, "w") as f:
                json.dump(data, f, indent=2)
            print("\033[32mData saved successfully\033[0m")
        except Exception as e:
            print(f"\033[31mError saving data: {e}\033[0m")

    # ------------------------------------------------------------------ load
    def load(self):
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)

            self.candidates = {
                int(k): Candidate.from_dict(v)
                for k, v in data.get("candidates", {}).items()
            }
            self.candidate_id_counter = data.get("candidate_id_counter", 1)

            self.voters = {
                int(k): Voter.from_dict(v)
                for k, v in data.get("voters", {}).items()
            }
            self.voter_id_counter = data.get("voter_id_counter", 1)

            self.admins = {
                int(k): Admin.from_dict(v)
                for k, v in data.get("admins", {}).items()
            }
            self.admin_id_counter = data.get("admin_id_counter", 1)

            self.stations = {
                int(k): VotingStation.from_dict(v)
                for k, v in data.get("stations", {}).items()
            }
            self.station_id_counter = data.get("station_id_counter", 1)

            self.positions = {
                int(k): Position.from_dict(v)
                for k, v in data.get("positions", {}).items()
            }
            self.position_id_counter = data.get("position_id_counter", 1)

            self.polls = {
                int(k): Poll.from_dict(v)
                for k, v in data.get("polls", {}).items()
            }
            self.poll_id_counter = data.get("poll_id_counter", 1)

            self.votes = [Vote.from_dict(v) for v in data.get("votes", [])]
            self.audit_log = data.get("audit_log", [])
            print("\033[32mData loaded successfully\033[0m")
        except Exception as e:
            print(f"\033[31mError loading data: {e}\033[0m")
