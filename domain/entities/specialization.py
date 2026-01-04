# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Specialization(object):

    def __init__(
            self,
            candidate_id: str,
            specialization_name: str,
            specialization_reason: str,
            specialization_interest: bool,
            active: bool
    ):
        self.candidate_id = candidate_id
        self.specialization_name = specialization_name
        self.specialization_reason = specialization_reason
        self.specialization_interest = specialization_interest
        self.active = active
