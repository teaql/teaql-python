import os
from .context import UserContext
from teaql.provider.sqlite import create_sqlite_service
from teaql.provider.mysql import create_mysql_service
from teaql.provider.postgres import create_postgres_service

class ServiceRuntimeFromEnv:
    @staticmethod
    def build_context() -> UserContext:
        context = UserContext.new()
        # Initialize context based on common teaql environment variables
        env_user = os.environ.get("TEAQL_USER", "")
        if env_user:
            context.set_user_identifier(env_user)
            
        db_url = os.environ.get("TEAQL_DB_URL") or os.environ.get("DATABASE_URL")
        if db_url:
            data_service = None
            def connect(data_service):
                if db_url.startswith("sqlite://") or db_url.startswith("file:"):
                    return create_sqlite_service(db_url)
                if db_url.startswith("mysql://"):
                    return create_mysql_service(db_url)
                if db_url.startswith("postgres://") or db_url.startswith("postgresql://"):
                    return create_postgres_service(db_url)
                return data_service

            data_service = connect(data_service)
                
            if data_service:
                context.insert_resource("dataService", data_service)
        
        return context
