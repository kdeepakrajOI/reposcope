"""Tech Stack Analyzer - Identifies frameworks, databases, and tools"""

from pathlib import Path
from typing import List, Set, Dict, Any


# Technology patterns to detect in dependencies
TECH_PATTERNS = {
    # JavaScript/TypeScript Frameworks
    'React': ['react', 'react-dom', 'react-native'],
    'Angular': ['@angular/core', '@angular/common'],
    'Vue': ['vue', 'vuex', 'vue-router'],
    'Next.js': ['next'],
    'Nuxt': ['nuxt'],
    'Express': ['express'],
    'Koa': ['koa'],
    'Fastify': ['fastify'],
    'NestJS': ['@nestjs/core'],
    'Svelte': ['svelte'],
    
    # Python Frameworks
    'Flask': ['flask'],
    'Django': ['django'],
    'FastAPI': ['fastapi'],
    'Tornado': ['tornado'],
    'Pyramid': ['pyramid'],
    'Sanic': ['sanic'],
    'Streamlit': ['streamlit'],
    
    # Java Frameworks
    'Spring Boot': ['spring-boot', 'org.springframework.boot:spring-boot'],
    'Spring': ['springframework', 'org.springframework:spring'],
    'Quarkus': ['quarkus', 'io.quarkus:quarkus'],
    'Micronaut': ['micronaut', 'io.micronaut:micronaut'],
    
    # .NET Frameworks
    'ASP.NET Core': ['Microsoft.AspNetCore'],
    'Entity Framework': ['Microsoft.EntityFrameworkCore'],
    
    # Databases
    'PostgreSQL': ['pg', 'psycopg2', 'psycopg2-binary', 'node-postgres'],
    'MySQL': ['mysql', 'mysql2', 'pymysql', 'mysqlclient'],
    'MongoDB': ['mongoose', 'pymongo', 'mongodb'],
    'Redis': ['redis', 'ioredis', 'redis-py'],
    'SQLite': ['sqlite3', 'better-sqlite3'],
    'Elasticsearch': ['elasticsearch', '@elastic/elasticsearch'],
    'Cassandra': ['cassandra-driver'],
    
    # ORMs
    'Sequelize': ['sequelize'],
    'TypeORM': ['typeorm'],
    'Prisma': ['@prisma/client', 'prisma'],
    'SQLAlchemy': ['sqlalchemy', 'SQLAlchemy'],
    'Hibernate': ['hibernate', 'org.hibernate:hibernate'],
    
    # Testing
    'Jest': ['jest'],
    'Mocha': ['mocha'],
    'Pytest': ['pytest'],
    'JUnit': ['junit', 'org.junit'],
    'TestNG': ['testng', 'org.testng:testng'],
    
    # Build Tools
    'Webpack': ['webpack'],
    'Vite': ['vite'],
    'Rollup': ['rollup'],
    'Parcel': ['parcel'],
    'Babel': ['@babel/core', 'babel-core'],
    
    # Cloud/Infrastructure
    'AWS SDK': ['aws-sdk', 'boto3', 'botocore'],
    'Azure SDK': ['azure', '@azure/'],
    'Google Cloud': ['@google-cloud/', 'google-cloud'],
    'Terraform': ['terraform'],
    
    # Message Queues
    'RabbitMQ': ['amqplib', 'pika'],
    'Kafka': ['kafkajs', 'kafka-python', 'confluent-kafka'],
    
    # GraphQL
    'GraphQL': ['graphql', 'apollo-server', '@apollo/server', 'graphene'],
    'Apollo': ['apollo-server', '@apollo/server', 'apollo-client'],
    
    # Authentication
    'Passport': ['passport'],
    'JWT': ['jsonwebtoken', 'pyjwt'],
    'OAuth': ['oauth', 'oauth2'],
    
    # UI Libraries
    'Material-UI': ['@mui/material', '@material-ui/core'],
    'Ant Design': ['antd'],
    'Bootstrap': ['bootstrap', 'react-bootstrap'],
    'Tailwind CSS': ['tailwindcss'],
    'Chakra UI': ['@chakra-ui/react'],
    
    # State Management
    'Redux': ['redux', 'react-redux'],
    'MobX': ['mobx', 'mobx-react'],
    'Zustand': ['zustand'],
    'Recoil': ['recoil'],
    
    # Other Tools
    'Docker': ['docker', 'docker-compose'],
    'Kubernetes': ['kubernetes', 'k8s'],
    'Nginx': ['nginx'],
    'Celery': ['celery'],
}

# File patterns to detect technologies
FILE_PATTERNS = {
    'Docker': ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml', '.dockerignore'],
    'Kubernetes': ['k8s/', 'kubernetes/', '*.yaml', 'kustomization.yaml'],
    'Terraform': ['*.tf', 'terraform.tfvars'],
    'Ansible': ['ansible/', 'playbook.yml', '*.ansible.yml'],
    'GitHub Actions': ['.github/workflows/'],
    'GitLab CI': ['.gitlab-ci.yml'],
    'Jenkins': ['Jenkinsfile'],
    'CircleCI': ['.circleci/'],
    'Travis CI': ['.travis.yml'],
}


class TechStackAnalyzer:
    """Analyzes technology stack from dependencies and files."""
    
    def __init__(self, repo_path: str, dependencies: Dict[str, Any] = None):
        """
        Initialize the tech stack analyzer.
        
        Args:
            repo_path: Path to the repository
            dependencies: Optional pre-parsed dependencies
        """
        self.repo_path = Path(repo_path)
        self.dependencies = dependencies or {}
    
    def analyze_tech_stack(self) -> List[str]:
        """
        Analyze and identify the technology stack.
        
        Returns:
            List of detected technologies
        """
        tech_stack = set()
        
        # Detect from dependencies
        tech_stack.update(self._detect_from_dependencies())
        
        # Detect from file patterns
        tech_stack.update(self._detect_from_files())
        
        return sorted(list(tech_stack))
    
    def get_detailed_tech_stack(self) -> Dict[str, List[str]]:
        """
        Get a categorized view of the tech stack.
        
        Returns:
            Dictionary mapping categories to technologies
        """
        all_tech = self.analyze_tech_stack()
        
        categories = {
            'Frontend': ['React', 'Angular', 'Vue', 'Svelte', 'Next.js', 'Nuxt'],
            'Backend': ['Express', 'Flask', 'Django', 'FastAPI', 'Spring Boot', 'NestJS'],
            'Database': ['PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'SQLite', 'Elasticsearch'],
            'Testing': ['Jest', 'Mocha', 'Pytest', 'JUnit', 'TestNG'],
            'DevOps': ['Docker', 'Kubernetes', 'Terraform', 'GitHub Actions', 'GitLab CI'],
            'Cloud': ['AWS SDK', 'Azure SDK', 'Google Cloud'],
        }
        
        result = {category: [] for category in categories}
        result['Other'] = []
        
        for tech in all_tech:
            categorized = False
            for category, tech_list in categories.items():
                if tech in tech_list:
                    result[category].append(tech)
                    categorized = True
                    break
            if not categorized:
                result['Other'].append(tech)
        
        # Remove empty categories
        return {k: v for k, v in result.items() if v}
    
    def _detect_from_dependencies(self) -> Set[str]:
        """Detect technologies from dependency lists."""
        detected = set()
        
        # Get all dependency names
        all_deps = []
        for pkg_manager, deps_data in self.dependencies.items():
            if isinstance(deps_data, dict):
                if 'dependencies' in deps_data:
                    all_deps.extend(deps_data['dependencies'].keys())
                if 'devDependencies' in deps_data:
                    all_deps.extend(deps_data['devDependencies'].keys())
        
        # Check against patterns
        for tech_name, patterns in TECH_PATTERNS.items():
            for pattern in patterns:
                for dep in all_deps:
                    if pattern.lower() in dep.lower():
                        detected.add(tech_name)
                        break
        
        return detected
    
    def _detect_from_files(self) -> Set[str]:
        """Detect technologies from file patterns."""
        detected = set()
        
        for tech_name, patterns in FILE_PATTERNS.items():
            for pattern in patterns:
                if self._has_file_pattern(pattern):
                    detected.add(tech_name)
                    break
        
        return detected
    
    def _has_file_pattern(self, pattern: str) -> bool:
        """Check if a file pattern exists in the repository."""
        try:
            # Handle directory patterns
            if pattern.endswith('/'):
                dir_name = pattern.rstrip('/')
                for item in self.repo_path.rglob('*'):
                    if item.is_dir() and item.name == dir_name:
                        return True
                return False
            
            # Handle wildcard patterns
            if '*' in pattern:
                return len(list(self.repo_path.rglob(pattern))) > 0
            
            # Handle exact file names
            return (self.repo_path / pattern).exists()
        except:
            return False


def analyze_tech_stack(repo_path: str, dependencies: Dict[str, Any] = None) -> List[str]:
    """
    Convenience function to analyze technology stack.
    
    Args:
        repo_path: Path to the repository
        dependencies: Optional pre-parsed dependencies
        
    Returns:
        List of detected technologies
    """
    analyzer = TechStackAnalyzer(repo_path, dependencies)
    return analyzer.analyze_tech_stack()
