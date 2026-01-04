# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form
from service_layer.exceptions.tdp_error import TdpErrorCode, TdpErrorMessage


class ElasticError(Exception):
    pass


class CustomException(Exception):
    """
    Custom Exception
    """
    def __init__(self, messages: str, code: str):
        """
        Initilize CustomException.
        Parameters:
            messages: Error Message.
            code: Error Code.
        """
        self.messages = messages
        self.code = code


class TdpException(Exception):
    """
    Tdp Custom Exception
    """

    def __init__(self, messages: TdpErrorMessage, code: TdpErrorCode):
        """
        Initilize TdpException.
        Parameters:
            messages: Message of type TdpErrorMessage
            code: Message of type TdpErrorCode
        """
        self.messages = messages.value
        self.code = code.value
