# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List


class JobFeedback(object):

    def __init__(
            self,
            candidate_id: str,
            job_id: str,
            preferred: bool,
            rating: int,
            relevant: List[str],
            reason: str

    ):
        self.job_id = job_id
        self.candidate_id = candidate_id
        self.preferred = preferred
        self.rating = rating
        self.reason = reason
        self.relevant = relevant
