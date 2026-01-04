# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional

class ExpressInterest(object):

    def __init__(
            self,
            candidate_id: str,
            job_id: str,
            applied_on: Optional[str]

    ):
        self.candidate_id = candidate_id
        self.job_id = job_id
        self.applied_on = applied_on
