from typing import List

from service_layer.uow.abstract_uow.pathfinder_uow import PathfinderUoW


class DashboardEntityService:
    """
    EntityService is used to fetch data from database.
    All method of this service are static methods.
    """

    @staticmethod
    def get_all_candidate_preferences(candidates: list, uow: PathfinderUoW):
        """
        Preferences check for all candidates.

        Parameters:
            candidates (list): Candidate ids.
            uow (PathfinderUoW): Pathfinder sql uow.
        """
        preference_candidate_list = None
        with uow:
            preference_candidate_list = list(uow.session.execute(
                """select distinct(candidate_id) from preferences where candidate_id in :candidate_ids;""",
                dict(candidate_ids=candidates)
            ))
        return preference_candidate_list

    @staticmethod
    def get_all_candidate_skills(candidates: list, uow: PathfinderUoW):

        """
        skill check for all candidates.

        Parameters:
            candidates (list): Candidate ids.
            uow (PathfinderUoW): Pathfinder sql uow.

        """
        skills_candidate_list = None
        with uow:
            skills_candidate_list = list(uow.session.execute(
                """select distinct(candidate_id) from skill where candidate_id in :candidate_ids;""",
                dict(candidate_ids=candidates)
            ))
        return skills_candidate_list

    @staticmethod
    def get_all_candidate_tittle(candidates: list, uow: PathfinderUoW):
        candidate_title_list = None
        with uow:
            candidate_title_list = list(uow.session.execute(
                """select distinct(candidate_id) from candidate where title is not null and candidate_id in :candidate_ids;""",
                dict(candidate_ids=candidates)
            ))
        return candidate_title_list

    @staticmethod
    def get_all_candidates_certificates(candidates: list, uow: PathfinderUoW):
        certificate_candidates = None
        with uow:
            certificate_candidates = list(uow.session.execute(
                "SELECT distinct(candidate_id) FROM certificate where candidate_id in :candidate_ids group by candidate_id;",
                dict(candidate_ids=candidates)
            ))
        return certificate_candidates

    @staticmethod
    def get_all_candidates_visa(candidates: list, uow: PathfinderUoW):
        visa_candidates = None
        with uow:
            visa_candidates = list(uow.session.execute(
                "SELECT distinct(candidate_id) FROM visa_details where candidate_id in :candidate_ids group by candidate_id;",
                dict(candidate_ids=candidates)
            ))
        return visa_candidates

    @staticmethod
    def get_all_workexp_candidates(candidates: list, uow: PathfinderUoW):
        workexp_candidates = None
        with uow:
            workexp_candidates = list(uow.session.execute(
                "SELECT distinct(candidate_id) FROM work_experience where candidate_id in :candidate_ids group by candidate_id;",
                dict(candidate_ids=candidates)
            ))
        return workexp_candidates

    @staticmethod
    def get_all_education_candidates(candidates: list, uow: PathfinderUoW):
        education_candidates = None
        with uow:
            education_candidates = list(uow.session.execute(
                "SELECT distinct(candidate_id) FROM education  where candidate_id in :candidate_ids group by candidate_id;",
                dict(candidate_ids=candidates)
            ))
        return education_candidates

    @staticmethod
    def get_all_resume_candidates(candidates: list, uow: PathfinderUoW):
        resume_candidates = None
        with uow:
            resume_candidates = list(uow.session.execute(
                "SELECT DISTINCT candidate_id FROM candidate where resume_url is not null and candidate_id in :candidate_ids",
                dict(candidate_ids=candidates)
            ))
        return resume_candidates

    @staticmethod
    def get_all_picture_url_candidates(candidates: list, uow: PathfinderUoW):
        picture_url_candidates = None
        with uow:
            picture_url_candidates = list(uow.session.execute(
                "SELECT distinct(candidate_id) FROM candidate where picture_url is not null and candidate_id in :candidate_ids",
                dict(candidate_ids=candidates)
            ))
        return picture_url_candidates

    @staticmethod
    def get_picture_url(minio_obj, candidate):
        try:
            file_url_object = minio_obj.fetch(None, candidate['picture_url'], generate_url=True,
                                              minutes=5)
            if file_url_object['success']:
                picture_url  = file_url_object['data']
            else:
                picture_url = None
        except:
            picture_url = None
        return picture_url