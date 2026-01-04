# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class BusinessUnit(object):

    def __init__(
            self,
            name: str,
            short_name: str,
            description: str,
            status: str,
            primary_parent: str,
            primary_location: str,
            cost_center: str
    ):
        self.name = name,
        self.short_name = short_name,
        self.description = description
        self.status = status,
        self.primary_parent = primary_parent
        self.primary_location = primary_location
        self.cost_center = cost_center
