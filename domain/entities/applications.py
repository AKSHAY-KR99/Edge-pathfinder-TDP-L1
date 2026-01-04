# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional


class Applications(object):

    def __init__(
            self,
            job_id: str,
            candidate_id: str,
            application_status: Optional[str],
            rejection_reason: Optional[str],
            applied_on: Optional[str]
    ):
        self.job_id = job_id
        self.candidate_id = candidate_id
        self.application_status = application_status
        self.rejection_reason = rejection_reason
        self.applied_on = applied_on
