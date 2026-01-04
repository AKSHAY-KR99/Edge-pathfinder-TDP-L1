# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List, Optional
from domain.events import pathfinder_events


class ProjectCandidate(object):

    def __init__(
            self,
            candidate_id: str,
            project_name: str,
            project_id: str,
            assignment_start_date: str,
            assignment_end_date: str,
            responsibilities: str,
            is_current_employee: bool,
            skills: List[str],
            role_id: str,
            account_id: str,
            allocation_percentage: int,
            members: List[str],
            cand_proj_id: str,
            parsed_role_name: Optional[str]=None,
            is_company_project: Optional[bool]=None
    ):
        self.candidate_id = candidate_id
        self.project_name = project_name
        self.project_id = project_id
        self.assignment_start_date = assignment_start_date
        self.assignment_end_date = assignment_end_date
        self.responsibilities = responsibilities
        self.is_current_employee = is_current_employee
        self.skills = skills
        self.role_id = role_id
        self.account_id = account_id
        self.allocation_percentage = allocation_percentage
        self.members = members
        self.parsed_role_name = parsed_role_name
        self.cand_proj_id = cand_proj_id
        self.is_company_project = is_company_project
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
            pathfinder_events.UpsertCandidateProjectElastic(
                self.candidate_id, self.project_name, self.project_id, self.assignment_start_date,
                self.assignment_end_date, self.responsibilities, self.is_current_employee, self.skills,
                self.role_id, self.account_id, self.allocation_percentage, self.members, self.parsed_role_name,
                self.cand_proj_id,self.is_company_project
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateCandidateProjectElastic(
                self.candidate_id, self.project_name, self.project_id, self.assignment_start_date,
                self.assignment_end_date, self.responsibilities, self.is_current_employee, self.skills,
                self.role_id, self.account_id, self.allocation_percentage, self.members, self.parsed_role_name,
                self.cand_proj_id,self.is_company_project
            )
        )


class DeleteCandidateProject(object):

    def __init__(
            self,
            cand_proj_id: str,
            cand_id: str
    ):
        self.cand_proj_id = cand_proj_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_project_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateProjectFromElastic(
                    self.cand_proj_id, self.cand_id
                )
        )
