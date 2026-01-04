from datetime import datetime

import jwt


def extract_rm_id(rm_info: list):
    """
    Takes the RM(Resource manager)
    details from the Job custom
    table as a list and extracts the id's
    """
    rm_ids = []
    if rm_info:
        for rm in rm_info:
            if rm.get('candidate_id', None):
                rm_ids.append(rm['candidate_id'])
    return rm_ids


def get_manager_id_from_access_token(user_access_token: str):
    """

    Args:
        user_access_token:

    Returns:
        user id with the help of jwt decode
    """

    decoded_data = jwt.decode(str.replace(user_access_token, 'Bearer ', ''), algorithms=["HS256"],
               options={"verify_signature": False})

    return decoded_data.get('preferred_username', '').encode('utf-8')


def string_date_converter(str_date: str):
    """
    This method used to convert string dates into actual date format
    """
    converted_date = datetime.strptime(str_date, '%Y-%m-%d').date()
    return converted_date
