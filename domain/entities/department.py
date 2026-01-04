# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

class Department(object):

    def __init__(
            self,
            function_name: str,
            short_name: str,
            description: str,
            function_status: str,
            primary_parent: str,
            primary_location: str,
            cost_center: str
    ):
        self.function_name = function_name
        self.short_name = short_name
        self.description = description
        self.function_status = function_status
        self.primary_parent = primary_parent
        self.primary_location = primary_location
        self.cost_center = cost_center
