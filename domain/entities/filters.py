# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from typing import List


class Filters(object):

    def __init__(
            self,
            app_id: str,
            filter_id: str,
            display_name: str,
            filter_type: str,
            filter_category: str,
            values: List[str],
            api: str,
            api_method: str,
            master_table: str,
            allow_past_dates: str,
            allow_future_dates: str
    ):
        self.app_id = app_id
        self.filter_id = filter_id
        self.display_name = display_name,
        self.filter_type = filter_type,
        self.filter_category = filter_category,
        self.values = values,
        self.api = api,
        self.api_method = api_method,
        self.master_table = master_table,
        self.allow_past_dates = allow_past_dates,
        self.allow_future_dates = allow_future_dates
