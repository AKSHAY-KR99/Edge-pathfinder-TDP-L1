# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from domain.events import pathfinder_events


class Skill(object):

    def __init__(
            self,
            name: str,
            skill_type: str,
            proficiency: str,
            candidate_id: str,
            experience_in_years: int,
            experience_in_months: int,
            last_used_month: int,
            last_used_year: int,
            cand_skill_id: str
    ):
        self.id = None
        self.name = name
        self.skill_type = skill_type
        self.candidate_id = candidate_id
        self.proficiency = proficiency
        self.experience_in_years = experience_in_years
        self.experience_in_months = experience_in_months
        self.last_used_month = last_used_month
        self.last_used_year = last_used_year
        self.cand_skill_id = cand_skill_id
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
            pathfinder_events.UpsertCandidateSkillOnElastic(
                self.name, self.skill_type, self.proficiency, self.candidate_id, self.experience_in_years,
                self.experience_in_months, self.last_used_month, self.last_used_year, self.cand_skill_id
            )
        )

    def update_elastic(self):
        self.events.append(
            pathfinder_events.UpdateCandidateSkillOnElastic(
                self.name, self.skill_type, self.proficiency, self.candidate_id, self.experience_in_years,
                self.experience_in_months, self.last_used_month, self.last_used_year, self.cand_skill_id
            )
        )


class DeleteCandidateSkill(object):

    def __init__(
            self,
            cand_skill_id: str,
            cand_id: str
    ):
        self.cand_skill_id = cand_skill_id
        self.cand_id = cand_id
        self.events = []

    def delete_cand_skill_on_elastic(self):
        self.events.append(
                pathfinder_events.DeleteCandidateSkillFromElastic(
                    self.cand_skill_id, self.cand_id
                )
        )
