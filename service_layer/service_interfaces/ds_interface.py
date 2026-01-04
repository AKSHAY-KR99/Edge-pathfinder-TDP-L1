# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

from service_layer.services.ds_services import DataScienceService
from service_layer.services.base_data_science_services import BaseDataScienceServices


class DSInterface:

    def __init__(self, gateway_config_param: str = 'default'):
        self.ds_interface = eval('self.{}_obj()'.format(gateway_config_param))

    def default_obj(self) -> BaseDataScienceServices:
        return DataScienceService()

