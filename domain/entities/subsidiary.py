# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form


class Subsidiary(object):

    def __init__(
            self,
            subsidiary_id: str,
            name: str,
            status: str,
            short_name: str,
            cost_center: str,
            effective_date: str,
            description: str,
            primary_industry: str,
            organisation_id: str
    ):
        self.subsidiary_id = subsidiary_id
        self.name = name
        self.status = status
        self.short_name = short_name
        self.cost_center = cost_center
        self.effective_date = effective_date
        self.description = description
        self.primary_industry = primary_industry
        self.organisation_id = organisation_id
