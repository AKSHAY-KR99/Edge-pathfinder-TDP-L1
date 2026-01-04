# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List
from domain.events import pathfinder_events


class CandidateApplicableTitle(object):

    def __init__(
            self,
            candidate_id: str,
            titles: List[str]
    ):
        self.candidate_id = candidate_id
        self.titles = titles
        self.events = []

    def update_candidate_profile_timestamp(self):
        self.events.append(
            pathfinder_events.UpdateCandidateProfileTimestamp(
                self.candidate_id
            )
        )
        return True
