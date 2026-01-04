# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from domain.events import pathfinder_events


class WorkExperience(object):

    def __init__(
            self,
            candidate_id: str,
            title: str,
            start_date: str,
            end_date: str,
            company: str,
            employment_type: str,
            location: str,
            responsibilities: str,
            current_working_status: bool,
            cand_work_exp_id: str
    ):
        self.candidate_id = candidate_id
        self.title = title
        self.start_date = start_date
        self.end_date = end_date
        self.company = company
        self.employment_type = employment_type
        self.location = location
        self.responsibilities = responsibilities
        self.current_working_status = current_working_status
        self.cand_work_exp_id = cand_work_exp_id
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
            pathfinder_events.UpsertWorkExperienceElastic(
                self.candidate_id, self.title, self.start_date, self.end_date, self.company,
                self.employment_type, self.location, self.responsibilities, self.current_working_status,
                self.cand_work_exp_id
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateWorkExperienceElastic(
                self.candidate_id, self.title, self.start_date, self.end_date, self.company,
                self.employment_type, self.location, self.responsibilities, self.current_working_status,
                self.cand_work_exp_id
            )
        )


class DeleteCandidateWorkExp(object):

    def __init__(
            self,
            cand_work_exp_id: str,
            cand_id: str
    ):
        self.cand_work_exp_id = cand_work_exp_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_work_exp_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateWorkExpFromElastic(
                    self.cand_work_exp_id, self.cand_id
                )
        )
