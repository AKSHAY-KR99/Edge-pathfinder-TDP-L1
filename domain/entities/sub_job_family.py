# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class SubJobFamily:

    def __init__(
            self,
            sub_job_family_id: str,
            sub_job_family_name: str,
            job_family_id: str
    ):
        self.sub_job_family_id = sub_job_family_id
        self.sub_job_family_name = sub_job_family_name
        self.job_family_id = job_family_id
