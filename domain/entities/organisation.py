# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Organisation(object):

    def __init__(
            self,
            org_id: str,
            org_name: str,
            org_status: str,
            short_name: str,
            cost_center: str,
            effective_date: str
    ):
        self.organisation_id = org_id
        self.org_name = org_name
        self.org_status = org_status
        self.short_name = short_name
        self.cost_center = cost_center
        self.effective_date = effective_date
