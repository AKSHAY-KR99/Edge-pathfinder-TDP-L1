# Copyright (C) 2020 EdGE Networks Private Limited - All Rights Reserved
# Unauthorized copying of this file, via any medium is strictly prohibited
# Proprietary and confidential, no part of this file may be replicated in any form

import os
import rollbar
import rollbar.contrib.flask
from flask_restful import Api, url_for
from flask import jsonify
from sys import exit as sys_exit
from twisted.web.server import Site
from twisted.internet import reactor
from sqlalchemy.orm import sessionmaker
from twisted.web.wsgi import WSGIResource
from twisted.python.threadpool import ThreadPool
from infrastructure.db.db_interface import DBInterface
from infrastructure.kv_store.redis import RedisKVStore
from flask import Flask, Blueprint, got_request_exception
from infrastructure.queue.queue_interface import QueueInterface
from service_layer.controllers.minio_controller import MinIOController
from service_layer.controllers.request_controller import RequestsController
from config_manager.config_manager import ConsulConfigManager, FileConfigManager
from utils import prometheus_config
import werkzeug

app = Flask(__name__, instance_relative_config=True)

if 'CONSUL_HOST' in os.environ and 'CONSUL_PORT' in os.environ and os.environ['CONSUL_HOST'] != 'None' and \
        os.environ['CONSUL_PORT'] != 'None' and os.environ['CONSUL_PATH'] != 'None' and \
        os.environ.get('CONSUL_HTTP_SCHEME') != 'None':
    configs = ConsulConfigManager(os.environ.get('CONSUL_HOST'), os.environ.get('CONSUL_PORT'),
                                  os.environ.get('CONSUL_PATH'), os.environ.get('CONSUL_HTTP_SCHEME'))
elif 'L1_CONFIG_PATH' in os.environ and os.environ['L1_CONFIG_PATH'] != 'None':
    configs = FileConfigManager(os.environ.get('L1_CONFIG_PATH'))
else:
    print('No Configuration Manager Found')
    sys_exit(1)

api_bp = Blueprint('l1', __name__)
api = Api(api_bp)

# App Level Configuration Variables
app.config['APP_MODE'] = configs.get_config_data('app').get('mode')
app.config['DATA_PUSH_POOL_MIN_SIZE'] = configs.get_config_data('app').get("DATA_PUSH_POOL_MIN_SIZE", 50)
app.config['DATA_PUSH_POOL_MAX_SIZE'] = configs.get_config_data('app').get("DATA_PUSH_POOL_MAX_SIZE", 50)
app.config['ETC'] = configs.get_config_data('etc')
app.config['GLOBAL_DB_INTERFACE'] = DBInterface(configs.get_config_data('global_db'))
app.config['GLOBAL_DB_SESSION'] = sessionmaker(bind=app.config['GLOBAL_DB_INTERFACE'].db_interface, twophase=False,
                                               autocommit=False, autoflush=False)
app.config['DB_INTERFACE'] = DBInterface(configs.get_config_data('db'))
app.config['DB_SESSION'] = sessionmaker(bind=app.config['DB_INTERFACE'].db_interface, twophase=False, autocommit=False,
                                        autoflush=False)
app.config['ELASTIC'] = DBInterface(configs.get_config_data('elastic')).db_interface
app.config['ELASTIC_JOB_INDEX'] = configs.get_config_data('elastic').get('job_index')
app.config['ELASTIC_CANDIDATE_INDEX'] = configs.get_config_data('elastic').get('candidate_index')
app.config['ELASTIC_APPLICATION_INDEX'] = configs.get_config_data('elastic').get('application_index')
app.config['KV_STORE'] = RedisKVStore(
    host=configs.get_config_data('redis').get('host'), port=configs.get_config_data('redis').get('port'),
    password=configs.get_config_data('redis').get('password'), db=configs.get_config_data('redis').get('db')
).get_connection()
app.config['TENANTS'] = configs.get_config_data('tenants')
app.config['KV_KEY_EXPIRY'] = configs.get_config_data('redis').get('expiry')
app.config['MINIO'] = MinIOController(**configs.get_config_data('minio'))
app.config['REQUESTS'] = RequestsController(**configs.get_config_data('requests'))
app.config['JSON_REQUEST_HEADERS'] = {'Content-Type': 'application/json'}
app.config['RESUME_PARSER'] = configs.get_config_data('ds_gateway').get('resume_parser_url')
app.config['PROFILE_SKILL_EXTRACTION'] = configs.get_config_data('ds_gateway').get('resume_skill_extraction_url')
app.config['PROFILE_SKILL_PREDICTION'] = configs.get_config_data('ds_gateway').get('resume_skill_prediction_url')
app.config['DS_SUGGESTIONS'] = configs.get_config_data('ds_gateway').get('suggestions_url')
app.config['SPECIALIZATION_RECOMMENDATIONS'] = \
    configs.get_config_data('ds_gateway').get('specialization_recommendations_url')
app.config['PROFILE_SPECIALIZATIONS'] = configs.get_config_data('ds_gateway').get('profile_specializations_url')
app.config['ROLE_SPECIALIZATIONS'] = configs.get_config_data('ds_gateway').get('role_specializations_url')
app.config['SKILL_RECOMMENDATIONS'] = configs.get_config_data('ds_gateway').get('skill_recommendations_url')
app.config['SKILL_TRENDS'] = configs.get_config_data('ds_gateway').get('skill_trending_url')
app.config['CAREER_PATH_BY_ROLE'] = configs.get_config_data('ds_gateway').get('career_paths_by_role_url')
app.config['CAREER_PATH_PREDICTIONS'] = configs.get_config_data('ds_gateway').get('career_path_prediction_url')
app.config['ROLE_TO_SKILL'] = configs.get_config_data('ds_gateway').get('role_to_skills_url')
app.config['JOB_RECOMMENDATIONS'] = configs.get_config_data('ds_gateway').get('job_recommendations_url')
app.config['EDCAST_X_API_KEY'] = configs.get_config_data('ed_cast').get('x_api_key')
app.config['EDCAST_SHARED_SECRET'] = configs.get_config_data('ed_cast').get('shared_secret')
app.config['EDCAST_EMAIL'] = configs.get_config_data('ed_cast').get('email')
app.config['EDCAST_AUTH_URL'] = configs.get_config_data('ed_cast').get('auth_url')
app.config['EDCAST_CARDS_URL'] = configs.get_config_data('ed_cast').get('pathways_url')
app.config['EDCAST_FETCH_LIMIT'] = configs.get_config_data('ed_cast').get('fetch_limit')
app.config['NEAR_SKILLS'] = configs.get_config_data('ds_gateway').get('near_skills_url')
app.config['ROLE_TO_TITLE'] = configs.get_config_data('ds_gateway').get('role_to_title_url')
app.config['QUEUE'] = QueueInterface(configs.get_config_data('queue')).queue_interface
app.config['TASKS'] = configs.get_config_data('tasks')
app.config['RULES_ENGINE_STOD_URL'] = configs.get_config_data('rules_engine').get('rules_engine_stod_url')
app.config['RULES_ENGINE'] = configs.get_config_data('rules_engine')
app.config['MAIL'] = configs.get_config_data('email_service').get('email_url')
app.config['ENCRYPT_KEY'] = configs.get_config_data('encryption').get('key')
app.config['JD_ANALYSIS_URL'] = configs.get_config_data('ds_gateway').get('jd_analysis_url')

#Tenant access control
app.config['TENANT_ACCESS_CONTROL'] = configs.get_config_data('tenant_access_control')

# Keycloak SSO Integration
keycloak_config = configs.get_config_data('sso_service')
app.config['KEYCLOAK_BASE_URL'] = keycloak_config.get('keycloak_base_url')
app.config['KEYCLOAK_TENANT_CONFIGS'] = keycloak_config.get('tenants')

# Hasura data acess API
app.config['HASURA_DATA_ACCESS'] = configs.get_config_data('graphql_configs')
app.config['TABLE_NAME_INDEX'] = configs.get_config_data('table_name_index')

@app.errorhandler(werkzeug.exceptions.BadRequest)
def handle_bad_request(e):
    return 'bad request!', 400


@app.after_request
def after_request_func(response):
    from service_layer.uow.sql_uow.pathfinder_sql_uow import session_pf
    from service_layer.uow.sql_uow.masters_sql_uow import session_master
    from service_layer.uow.sql_uow.ds_sql_uow import session_ds
    from service_layer.uow.sql_uow.auth_sql_uow import session_auth
    # print("after_request is running!")
    try:
        if session_pf is not None:
            # print("session_pf: ", session_pf)
            ##session.commit()
            session_pf.remove()
            # print("removed pf")
        if session_master is not None:
            # print("session_master: ", session_master)
            session_master.remove()
            # print("removed master")
        if session_auth is not None:
            # print("session_auth: ", session_auth)
            session_auth.remove()
            # print("removed auth")
        if session_ds is not None:
            # print("session_ds: ", session_ds)
            session_ds.remove()
            # print("removed ds")
    except Exception as e:
        print("\n************Exception\n\tafter_request:", e)
    return response


@app.before_first_request
def initialize():
    # Rollbar integration function
    rollbar.init(
        configs.get_config_data('rollbar').get('key'),
        configs.get_config_data('rollbar').get('env'),
        root=os.path.dirname(os.path.realpath(__file__)),
    )
    got_request_exception.connect(rollbar.contrib.flask.report_exception, app)


# Route Imports need to be at the bottom to ensure, there is no cyclic dependency
from routes import masters, pathfinder, ds, auth, email

# Health Check
api.add_resource(auth.HealthCheck, '/health-check')

# Authentication
api.add_resource(auth.Authenticate, '/login')
api.add_resource(auth.ForgotPassword, '/login/forgot_password')
api.add_resource(auth.ForgotPasswordVerifyToken, '/login/forgot_password/verify_token')
api.add_resource(auth.ResetPassword, '/login/reset_password')

# Masters End-points
api.add_resource(masters.RoleWrite, '/role')
api.add_resource(masters.RoleRead, '/masters/role/<role_id>','/masters/role/<role_id>/<name>')
api.add_resource(masters.LocationWrite, '/location')
api.add_resource(masters.LocationRead, '/location/<location_id>')
api.add_resource(masters.GradeWrite, '/grade')
api.add_resource(masters.GradeRead, '/grade/<grade_id>')
api.add_resource(masters.SubGradeWrite, '/sub_grade')
api.add_resource(masters.SubGradeRead, '/sub_grade/<sub_grade_id>')
api.add_resource(masters.AccountWrite, '/account')
api.add_resource(masters.PracticeMasterWrite, '/practice')
api.add_resource(masters.FunctionWrite, '/function')
api.add_resource(masters.OrganisationWrite, '/organisation')
api.add_resource(masters.SubsidiaryWrite, '/subsidiary')
api.add_resource(masters.SkillMasterWrite, '/skill')
api.add_resource(masters.TitleWrite, '/title')
api.add_resource(masters.JobFamilyWrite, '/job_family')
api.add_resource(masters.CareerStreamWrite, '/career_stream')
api.add_resource(masters.VisaMasterWrite, '/visa_master')
api.add_resource(masters.CertificateMasterWrite, '/certificate_master')
api.add_resource(masters.AccountAutoSuggestionsRead, '/masters/account_auto_suggestions/<search_string>')
api.add_resource(masters.GradeAutoSuggestionsRead, '/masters/grade_auto_suggestions/<search_string>')
api.add_resource(masters.SubGradeAutoSuggestionsRead, '/masters/sub_grade_auto_suggestions/<search_string>')
api.add_resource(masters.DepartmentAutoSuggestionsRead, '/masters/department_auto_suggestions/<search_string>')
api.add_resource(masters.FunctionAutoSuggestionsRead, '/masters/function_auto_suggestions/<search_string>')
api.add_resource(masters.LocationAutoSuggestionRead, '/masters/location_auto_suggestions/<search_string>')
api.add_resource(masters.RoleAutoSuggestionRead, '/masters/role_auto_suggestions/<search_string>')
api.add_resource(masters.ManagerAutoSuggestionRead, '/masters/manager_auto_suggestions/<search_string>')
api.add_resource(masters.JobFamilyAutoSuggestionRead, '/masters/job_family_auto_suggestions/<search_string>')
api.add_resource(masters.DownloadResume, '/masters/download_resume/<candidate_id>')
api.add_resource(masters.AddMembersRead, '/masters/add_members_list/<search_string>')
api.add_resource(masters.CountryAutoSuggestion, '/masters/country_suggested_list/<search_string>')
api.add_resource(masters.VisaAutoSuggestion, '/masters/visa_suggested_list/<search_string>')
api.add_resource(masters.CertificateAutoSuggestion, '/masters/certificate_auto_suggested/<search_string>')
api.add_resource(masters.ProjectAutoSuggestion, '/masters/project_auto_suggestions/<search_string>')

# DS Masters End-points
api.add_resource(ds.SkillSuggestions, '/masters/skill_auto_suggestions/<search_string>')
api.add_resource(ds.TitleSuggestions, '/masters/title_auto_suggestions/<search_string>')
api.add_resource(ds.DomainSuggestions, '/masters/domain_auto_suggestions/<search_string>')
api.add_resource(ds.CompanySuggestions, '/masters/company_auto_suggestions/<search_string>')
api.add_resource(ds.InstituteSuggestions, '/masters/institute_auto_suggestions/<search_string>')
api.add_resource(ds.RoleToTitleRecommendations, '/masters/role_to_title/<role>')

# Ingestion End-points
api.add_resource(pathfinder.PreferenceIngestionResource, '/ingestion/preferences')
api.add_resource(pathfinder.SkillIngestionResource, '/ingestion/skill')
api.add_resource(pathfinder.CertificationIngestionResource, '/ingestion/certificate')
api.add_resource(pathfinder.ProjectCandidateIngestionResource, '/ingestion/project_candidate')
api.add_resource(pathfinder.VisaDetailsIngestionResource, '/ingestion/visa_details')
api.add_resource(pathfinder.WorkExperienceIngestionResource, '/ingestion/work_experience')
api.add_resource(pathfinder.EducationIngestionResource, '/ingestion/education')
api.add_resource(pathfinder.ApplicationsIngestionResource, '/ingestion/applications','/ingestion/applications/<iwo>')
api.add_resource(pathfinder.CandidateIngestionResource, '/ingestion/candidate')
api.add_resource(pathfinder.CustomGradeSubGradeIngestionResource, '/ingestion/custom_job_grade_subgrade')
api.add_resource(pathfinder.CustomJobDataIngestionResource, '/ingestion/custom_data')
api.add_resource(pathfinder.CandidateIngestionRead, '/ingestion/candidate/<candidate_id>')

# Pathfinder End-points
api.add_resource(pathfinder.TenantAccessControl, "/pathfinder/tenant_access_control_check")
# dashboard apis
api.add_resource(pathfinder.ProfileAnalysisResource, "/pathfinder/dashboard/profile_analysis")
api.add_resource(pathfinder.OrganisationPreferenceResource, '/pathfinder/dashboard/<entity>/org_preference')
api.add_resource(pathfinder.OrganisationPreferenceCandidateResource,
                 '/pathfinder/dashboard/<entity>/org_preference/<preference_name>')
api.add_resource(pathfinder.TopTrendingSkillsDashboard, "/pathfinder/dashboard/trending_skills")
api.add_resource(pathfinder.TopTrendingSkillsCandidatesDashboard, '/pathfinder/dashboard/trending_skills/<skill_name>')
api.add_resource(pathfinder.ProfileStrengthDistribution, "/pathfinder/dashboard/profile_strength")
api.add_resource(pathfinder.InDemandSkillsSpecializations, '/pathfinder/dashboard/in_demand_skills_specialization')
api.add_resource(pathfinder.ExpressInterestedSpecialization, '/pathfinder/dashboard/interested_specializations')
api.add_resource(pathfinder.SmartJobsAnalysis, '/pathfinder/dashboard/smart_jobs')
api.add_resource(pathfinder.CareerPathProgressionDashboard, '/pathfinder/dashboard/career-path/choosen')
api.add_resource(pathfinder.UserSelectedCareerPath, '/pathfinder/dashboard/selected_career_path')
api.add_resource(pathfinder.NewCareerPathCreated, '/pathfinder/dashboard/new_career_path')
api.add_resource(pathfinder.InDemandSkillsAddedByUser, '/pathfinder/dashboard/in_demand_skills_user_interest')
api.add_resource(pathfinder.NewSpecialization, '/pathfinder/dashboard/new_specializations')
api.add_resource(pathfinder.SmartJobsdetailview, '/pathfinder/dashboard/smart_jobs_details')
api.add_resource(pathfinder.SmartJobsApplieddetailview, '/pathfinder/dashboard/smart_jobs_applied_details')
api.add_resource(pathfinder.TotalFilledSmartJobs, '/pathfinder/dashboard/filled_smart_jobs_details')
api.add_resource(pathfinder.TotalHotJobsDetails, '/pathfinder/dashboard/hot_smart_jobs_details')

api.add_resource(pathfinder.CandidateWrite, '/pathfinder/candidate')
api.add_resource(pathfinder.CandidateRead, '/pathfinder/candidate/<candidate_id>')
api.add_resource(pathfinder.JobWrite, '/pathfinder/job', '/pathfinder/job/<job_id>')
api.add_resource(pathfinder.CandidateMetadata, '/pathfinder/candidate_metadata/<candidate_id>')
api.add_resource(pathfinder.JobCustomMetadata, '/pathfinder/job_custom_metadata/<job_id>')
api.add_resource(pathfinder.JobMetadata, '/pathfinder/job_metadata/<job_id>')
api.add_resource(pathfinder.CandidateResume, '/pathfinder/resume', '/pathfinder/resume/<candidate_id>')
api.add_resource(pathfinder.CandidatePicture, '/pathfinder/picture')
api.add_resource(pathfinder.CertificatePicture, '/pathfinder/certificate_picture')
api.add_resource(pathfinder.SkillWrite, '/pathfinder/skill', '/pathfinder/skill/<skill_id>')
api.add_resource(pathfinder.SkillRead, '/pathfinder/skill/<candidate_id>')
api.add_resource(pathfinder.ApplicationsWrite, '/pathfinder/applications')
api.add_resource(pathfinder.AppliedJobsReadNew, '/pathfinder/applied_jobs/<candidate_id>')
api.add_resource(pathfinder.AppliedJobsRead, '/pathfinder/applied_jobs/<candidate_id>/<job_id>')
api.add_resource(pathfinder.LineManagerApproval, '/pathfinder/line_manager_approval')
api.add_resource(pathfinder.ProjectCandidateWrite, '/pathfinder/project_candidate')
api.add_resource(pathfinder.ProjectCandidateRead, '/pathfinder/project_candidate/<candidate_id>')
api.add_resource(pathfinder.ProjectJobWrite, '/pathfinder/project_job')
api.add_resource(pathfinder.CertificationWrite, '/pathfinder/certificate', '/pathfinder/certificate/<certificate_id>')
api.add_resource(pathfinder.CertificationRead, '/pathfinder/certificate/<candidate_id>')
api.add_resource(pathfinder.EducationRead, '/pathfinder/education/<candidate_id>')
api.add_resource(pathfinder.EducationWrite, '/pathfinder/education', '/pathfinder/education/<education_id>')
api.add_resource(pathfinder.WorkExperienceRead, '/pathfinder/work_experience/<candidate_id>')
api.add_resource(
    pathfinder.WorkExperienceWrite,
    '/pathfinder/work_experience',
    '/pathfinder/work_experience/<work_experience_id>'
)
api.add_resource(pathfinder.PreferencesWrite, '/pathfinder/preferences')
api.add_resource(pathfinder.PreferencesRead, '/pathfinder/preferences/<candidate_id>')
api.add_resource(pathfinder.SpecializationWrite, '/pathfinder/specialization')
api.add_resource(pathfinder.SpecializationRead, '/pathfinder/specialization/<candidate_id>')
api.add_resource(pathfinder.ProfileCompletion, '/pathfinder/profile_completion/<candidate_id>')
api.add_resource(pathfinder.VisaDetailsRead, '/pathfinder/visa_details/<candidate_id>')
api.add_resource(pathfinder.VisaDetailsWrite, '/pathfinder/visa_details', '/pathfinder/visa_details/<visa_id>')
api.add_resource(pathfinder.JobSearch, '/pathfinder/job_search')
api.add_resource(pathfinder.JobRecommendations, '/pathfinder/job_recommendations/<candidate_id>/<int:pg_no>')
api.add_resource(pathfinder.BookmarksWrite, '/pathfinder/bookmark', '/pathfinder/bookmark/<job_id>')
api.add_resource(pathfinder.BookmarkRead, '/pathfinder/bookmark/<candidate_id>')
api.add_resource(pathfinder.FetchFilters, '/pathfinder/filters/<candidate_id>/<app_id>')
api.add_resource(pathfinder.ExpressInterest, '/pathfinder/express_interest')
api.add_resource(pathfinder.JobDescriptionRead, '/pathfinder/job_description/<job_id>')
api.add_resource(pathfinder.JobSummaryRead, '/pathfinder/job_summary/<job_id>')
api.add_resource(pathfinder.JobCertificate, '/pathfinder/job_certificate/<job_id>')
api.add_resource(pathfinder.ProjectDetailsRead, '/pathfinder/project_details/<job_id>')
api.add_resource(pathfinder.JobFeedbackWrite, '/pathfinder/job_feedback')
api.add_resource(pathfinder.FetchTeam, '/pathfinder/fetch_team/<job_id>')
api.add_resource(pathfinder.ApplyFilters, '/pathfinder/apply_filters')
api.add_resource(pathfinder.SkillGapAnalysis, '/pathfinder/skill_gap/<candidate_id>/<job_id>')
api.add_resource(pathfinder.SocialProfileUpdate, '/pathfinder/social_profile')
api.add_resource(pathfinder.ApplicableDomainsRead, '/pathfinder/applicable_domains/<candidate_id>')
api.add_resource(pathfinder.ApplicableDomainsWrite, '/pathfinder/applicable_domains')
api.add_resource(pathfinder.ApplicableTitlesRead, '/pathfinder/applicable_titles/<candidate_id>')
api.add_resource(pathfinder.ApplicableTitlesWrite, '/pathfinder/applicable_titles')
api.add_resource(pathfinder.JobSearchApplyFilter, '/pathfinder/job_search_apply_filters')
api.add_resource(pathfinder.ResultFilters, '/pathfinder/result_filters')
api.add_resource(pathfinder.DataSharingResource, '/pathfinder/data_sharing/<table_name>')
api.add_resource(pathfinder.InterestedJobRead, '/pathfinder/interested_jobs/<candidate_id>')

# In-Demand Specialization End-points
api.add_resource(pathfinder.SpecializationFeedback, '/pathfinder/specialization_feedback')
api.add_resource(pathfinder.CandidateInterestedSkills, '/pathfinder/add_interested_skills')
api.add_resource(
    pathfinder.SpecializationRecommendations, '/pathfinder/fetch_specialization_recommendations/<candidate_id>'
)
api.add_resource(
    pathfinder.ProfileSpecializations, '/pathfinder/fetch_profile_specializations/<candidate_id>'
)
api.add_resource(
    pathfinder.SkillRecommendations, '/pathfinder/skill_recommendations/<candidate_id>'
)
api.add_resource(ds.SkillTrends, '/pathfinder/skill_trends/<skill>')
api.add_resource(pathfinder.CareerPath, '/pathfinder/career_path_by_role/<candidate_id>')
api.add_resource(
    pathfinder.CareerPathPredictions,
    '/pathfinder/career_path_predictions/<candidate_id>/<current_role>/<aspired_role>'
)
api.add_resource(pathfinder.RoleSkillRecommendations, '/pathfinder/role_to_skill/<role_name>/<candidate_id>')
api.add_resource(pathfinder.JobsBasedOnRole, '/pathfinder/jobs_on_role/<role_id>/<candidate_id>')
api.add_resource(
    pathfinder.FetchRoleSpecializations, '/pathfinder/fetch_role_specializations/<candidate_id>/<role_name>'
)
api.add_resource(pathfinder.ExpressInterestRole, '/pathfinder/express_interest_role')
api.add_resource(pathfinder.FetchInterestedCareerPath, '/pathfinder/interested_career_path/<candidate_id>')
api.add_resource(pathfinder.InterestedSpecializations, '/pathfinder/fetch_interested_specializations/<candidate_id>')
api.add_resource(pathfinder.FetchCandidateInterestedSkills, '/pathfinder/fetch_interested_skills/<candidate_id>')
api.add_resource(pathfinder.FetchCandidateCurrentStatus, '/pathfinder/fetch_candidate_current_status/<candidate_id>')
api.add_resource(pathfinder.SkillFeedback, '/pathfinder/skill_feedback')
api.add_resource(pathfinder.RevokeSpecializationInterest, '/pathfinder/revoke_specialization_interest')
api.add_resource(pathfinder.RevokeSkillInterest, '/pathfinder/revoke_skill_interest')
api.add_resource(pathfinder.BookmarkCareerPath,
                 '/pathfinder/bookmark_career', '/pathfinder/bookmark_career/<career_path_id>')
api.add_resource(pathfinder.FetchBookmarkedCareerPath, '/pathfinder/fetch_bookmarked_career/<candidate_id>')
api.add_resource(pathfinder.FetchCareerStats, '/pathfinder/fetch_career_stats/<candidate_id>/<role_id>')
api.add_resource(pathfinder.RevokeInterestCareerPath, '/pathfinder/revoke_interest_career_path')
api.add_resource(pathfinder.FetchInProgressCourses, '/pathfinder/fetch_in_progress_courses/<candidate_id>')
api.add_resource(pathfinder.FetchCompletedCourses, '/pathfinder/fetch_completed_courses/<candidate_id>')
api.add_resource(pathfinder.CoursesSkills, '/pathfinder/course_skill')
api.add_resource(pathfinder.CandidateRoleSkills, '/pathfinder/candidate_role_skills')

# Temporary APIs
api.add_resource(pathfinder.LineManagerApprovalTemp, '/pathfinder/line_manager_approval_temp')
api.add_resource(pathfinder.ApplicationsTemp, '/pathfinder/applications_temp')

api.add_resource(
    pathfinder.FetchCourses, '/pathfinder/fetch_courses_by_skill/<skill>', '/pathfinder/fetch_courses_by_skills'
)
api.add_resource(pathfinder.AddInterestedCourses, '/pathfinder/add_interested_courses')
api.add_resource(pathfinder.MarkCourseCompleted, '/pathfinder/mark_course_complete')

# Email End-point
api.add_resource(email.SendMail, '/send_mail')

app.register_blueprint(api_bp)

# Integrate Prometheus
metrics = prometheus_config.integrate_prometheus_metrics(app)


def main(options):
    app.debug = options.debug_mode
    port = options.app_port
    try:
        print('Running Twisted Server on Port: {}'.format(port))
        thread_pool = ThreadPool(app.config.get('DATA_PUSH_POOL_MIN_SIZE'), app.config.get('DATA_PUSH_POOL_MAX_SIZE'))
        thread_pool.start()
        reactor.addSystemEventTrigger('after', 'shutdown', thread_pool.stop)
        resource = WSGIResource(reactor, thread_pool, app)
        site = Site(resource)
        reactor.listenTCP(port, site, interface="0.0.0.0")
        if not reactor.running:
            reactor.run()
    except ImportError:
        sys_exit(1)
