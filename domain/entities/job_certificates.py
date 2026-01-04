# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class JobCertificates(object):

    def __init__(
            self,
            certificate_name: str,
            certificate_id: str,
            issued_by: str,
            job_id: str
    ):
        self.certificate_name = certificate_name
        self.certificate_id = certificate_id
        self.issued_by = issued_by
        self.job_id = job_id
