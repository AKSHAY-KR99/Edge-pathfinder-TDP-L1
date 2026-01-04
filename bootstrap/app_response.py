# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

"""
Contains generic response for all existing api
"""


def get_response(results="No data found", message='Operation successful', code=2000, success=True):
    """
    Used for sending response along with status codes.

    Parameters:
        results (Any): Data to be sent as response. Default - No data found
        message (str): Api response message. Default - Operation successful
        code (str): Internal status code of api. Default - 2000
        success (bool): This is a request object. Default True
    Returns:
        Response of type dictionary.
    Raises:
        None
    """
    return dict(results=results, message=message, code=code, success=success)


def response_list(results=[]):
    return dict(results=results, count=len(results))
