# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from datetime import date
from typing import List


class CertificateMaster(object):

    def __init__(
            self,
            certificate_id: str,
            certificate_name: str,
            issued_by: str,
            certification_url: str,
            skills: List[str],
            effective_date: date,
            validity: date,
            activate: bool

    ):
        self.certificate_id = certificate_id
        self.certificate_name = certificate_name
        self.issued_by = issued_by
        self.certification_url = certification_url
        self.skills = skills
        self.effective_date = effective_date
        self.validity = validity
        self.activate = activate
