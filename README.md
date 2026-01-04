**Talent Decision Platform**
-

[![pipeline status](https://code.getedge.ai/edge-platform/l1/tdp-l1/badges/qa/pipeline.svg)](https://code.getedge.ai/edge-platform/l1/tdp-l1/-/commits/qa) 

[![Quality gate](https://sast.hirealchemy.com/api/project_badges/quality_gate?project=TDP-L1&token=afe130e68fc9142a57d22f9984ec28650f90b07d)](https://sast.hirealchemy.com/dashboard?id=TDP-L1)

Installation Instructions:
-
1. Clone Code Base:

        mkdir -p /opt/edge/
        git clone git@code.edgenetworks.in:edge-platform/l1/tdp-l1.git
        cd /opt/edge/tdp-l1

2. Create config folder
   
        mkdir -p /opt/edge/config
        scp /opt/edge/tdp-l1/config_template.ini /opt/edge/config/config.ini
        
        
2. Build and Tag Docker:

        docker build -t tdp-l1 .
        
3. Run Docker Image:

        docker run -d -v /opt/edge/tdp-l1:/TDP-L1 --env L1_CONFIG_PATH=/config/config.ini --name TDP-L1 --net host tdp-l1:latest
        
4. Download Postgresql Docker or Install it manually.

        docker pull postgres:12.3
        docker run --name postgre-12.3-server01 -e POSTGRES_PASSWORD=p -p 5432:5432 -d postgres:12.3
        
5. Create Database on Postgresql

        docker exec -it postgre-12.3-server01 bash
        psql -U postgres
        CREATE DATABASE tdp_global_db WITH OWNER = postgres ENCODING = 'UTF8' LC_COLLATE = 'en_US.utf8' LC_CTYPE = 'en_US.utf8' TABLESPACE = pg_default CONNECTION LIMIT = -1;
        CREATE DATABASE <tenant_name>_tenant_db WITH OWNER = postgres ENCODING = 'UTF8' LC_COLLATE = 'en_US.utf8' LC_CTYPE = 'en_US.utf8' TABLESPACE = pg_default CONNECTION LIMIT = -1;
   
   eg.

        CREATE DATABASE tdp_global_db WITH OWNER = postgres ENCODING = 'UTF8' LC_COLLATE = 'en_US.utf8' LC_CTYPE = 'en_US.utf8' TABLESPACE = pg_default CONNECTION LIMIT = -1;
           CREATE DATABASE tdp_tenant_db WITH OWNER = postgres ENCODING = 'UTF8' LC_COLLATE = 'en_US.utf8' LC_CTYPE = 'en_US.utf8' TABLESPACE = pg_default CONNECTION LIMIT = -1;
        or CREATE DATABASE hcl_tenant_db WITH OWNER = postgres ENCODING = 'UTF8' LC_COLLATE = 'en_US.utf8' LC_CTYPE = 'en_US.utf8' TABLESPACE = pg_default CONNECTION LIMIT = -1;
         
6. Migrate DB Schema:
    
        docker exec -it <tdp-l1 container_id> bash
        python migrations-global/manage.py version_control postgresql://<user-name>:<password>@<host>:<port>/<database> migrations-global
        migrate upgrade --repository=migrations-global --url=postgresql://<user-name>:<password>@<host>:<port>/<database>
        python migrations/manage.py version_control postgresql://<user-name>:<password>@<host>:<port>/<database> migrations
        migrate upgrade --repository=migrations --url=postgresql://<user-name>:<password>@<host>:<port>/<database>
   
   eg.
   
        python migrations-global/manage.py version_control postgresql://postgres:root@localhost:5432/tdp_global_db migrations-global
        python migrations/manage.py version_control postgresql://postgres:root@localhost:5432/tdp_l1 migrations
        migrate upgrade --repository=migrations-global --url=postgresql://postgres:root@localhost:5432/tdp_global_db
        migrate upgrade --repository=migrations --url=postgresql://postgres:root@localhost:5432/tdp_l1
 
        
Basic Docker Commands:
-
1. Start Docker Container:
        
        docker start <container_id>
        
2. Stop Docker Container:

        docker stop <container_id>
        
3. List all Docker Containers:

        docker ps -a
        
4. List all Docker Images:

        docker images
        
5. Follow Docker Logs:

        docker logs <container_id> --follow
        
6. Delete Docker Container:

        docker rm <container_id>
        
7. Delete Docker Image:

        docker rmi <image_id>

MinIO Configuration:
-
1. Download MinIO Image from Docker:

        docker pull minio/minio

2. Run MinIO Container:

    **IMPORTANT:**
    Please ensure that, you provide the hostname of the VM on which MinIO is hosted for Production Instances in the *MINIO_DOMAIN* env variable while running the docker container else, all calls to MinIO will start failing.
    
        docker run -p 5334:9000 --name minio-azure-storage -e "MINIO_ACCESS_KEY=<azure_storage_access_key>" -e "MINIO_SECRET_KEY=<azure_storage_secret_key>" -e "MINIO_DOMAIN=<hostname or domain of the VM>" -d minio/minio gateway azure

3. Setup NGinX Configuration(for Production):

    **IMPORTANT**
    NGinX Configuration is required for production environments since, Pre-signed URLs are expected for downloading profiles. The template for NGinX configuration is present under *nginx_configuration* folder.
    Please ensure that, the name of the bucket is mentioned in the NGinX Configuration else, the redirection won't work.
 
4. App Configuration:
    
    The app configuration file needs to have the MinIO Configuration in the below format:

        [minio]
        access_key=<azure_storage_access_key>
        secret_key=<azure_storage_secret_key>
        storage_url=<hostname or domain of the VM> # This has to match with the hostname or domain mentioned in the Docker run command. 
        region=us-east-1 # This is the default region
        bucket=<azure_bucket_name>
        secured=1 # This parameter can be set as 0 if, HTTPS is not available. Please remember to set it as 1 for HTTPS else, all calls will fail.
