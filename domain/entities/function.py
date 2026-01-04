# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import Optional, List


class Function(object):

    def __init__(
            self,
            function_name: str,
            short_name: str,
            description: Optional[str],
            function_status: str,
            primary_parent: Optional[str],
            secondary_parents: Optional[List[str]],
            primary_location: Optional[str],
            other_locations: Optional[List[str]],
            cost_center: Optional[str]
    ):
        self.function_name = function_name
        self.short_name = short_name
        self.description = description
        self.function_status = function_status
        self.primary_parent = primary_parent
        self.secondary_parents = secondary_parents
        self.primary_location = primary_location
        self.other_locations = other_locations
        self.cost_center = cost_center
