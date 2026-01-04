# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from datetime import date
from domain.events import pathfinder_events


class VisaDetails(object):

    def __init__(
            self,
            candidate_id: str,
            visa_type: str,
            country: str,
            valid_from: date,
            valid_till: date,
            cand_visa_id: str

    ):
        self.candidate_id = candidate_id
        self.visa_type = visa_type
        self.country = country
        self.valid_from = valid_from
        self.valid_till = valid_till
        self.cand_visa_id = cand_visa_id
        self.events = []

    def update_candidate_profile_timestamp(self):
        self.events.append(
            pathfinder_events.UpdateCandidateProfileTimestamp(
                self.candidate_id
            )
        )
        return True

    def upsert_elastic(self):
        self.events.append(
            pathfinder_events.UpsertCandidateVisaElastic(
                self.candidate_id, self.visa_type, self.country, self.valid_from, self.valid_till, self.cand_visa_id
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateCandidateVisaElastic(
                self.candidate_id, self.visa_type, self.country, self.valid_from, self.valid_till, self.cand_visa_id
            )
        )


class DeleteCandidateVisa(object):

    def __init__(
            self,
            cand_visa_id: str,
            cand_id: str
    ):
        self.cand_visa_id = cand_visa_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_visa_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateVisaFromElastic(
                    self.cand_visa_id, self.cand_id
                )
        )