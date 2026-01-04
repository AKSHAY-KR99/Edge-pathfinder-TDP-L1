# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional
from domain.events import pathfinder_events


class Education(object):

    def __init__(
            self,
            candidate_id: str,
            institute: str,
            course: str,
            start_date: str,
            end_date: str,
            location_id: Optional[str],
            score: str,
            studying: bool,
            cand_education_id: str
    ):
        self.candidate_id = candidate_id
        self.institute = institute
        self.course = course
        self.start_date = start_date
        self.end_date = end_date
        self.location_id = location_id
        self.score = score
        self.studying = studying
        self.cand_education_id = cand_education_id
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
            pathfinder_events.UpsertCandidateEducationElastic(
                self.candidate_id, self.institute, self.course, self.start_date, self.end_date,
                self.location_id, self.score, self.studying, self.cand_education_id
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateCandidateEducationElastic(
                self.candidate_id, self.institute, self.course, self.start_date, self.end_date,
                self.location_id, self.score, self.studying, self.cand_education_id
            )
        )


class DeleteCandidateEducation(object):

    def __init__(
            self,
            cand_education_id: str,
            cand_id: str
    ):
        self.cand_education_id = cand_education_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_education_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateEducationFromElastic(
                    self.cand_education_id, self.cand_id
                )
        )
