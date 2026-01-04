# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List, Optional


class ProjectJob(object):

    def __init__(
            self,
            name: str,
            short_name: Optional[str],
            project_id: str,
            status: str,
            cost_center: Optional[str],
            effective_date: Optional[str],
            start_date: str,
            end_date: str,
            description: Optional[str],
            account_id: Optional[str],
            subsidiary_id: Optional[str],
            skills: Optional[List[str]]
    ):
        self.name = name
        self.short_name = short_name
        self.project_id = project_id
        self.status = status
        self.cost_center = cost_center
        self.effective_date = effective_date
        self.start_date = start_date
        self.end_date = end_date
        self.description = description
        self.account_id = account_id
        self.subsidiary_id = subsidiary_id
        self.skills = skills
