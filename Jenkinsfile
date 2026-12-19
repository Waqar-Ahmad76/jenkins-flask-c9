pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        APP_URL = 'http://localhost:5000'
    }

    stages {
        stage('Prepare .env') {
            steps {
                withCredentials([file(credentialsId: 'flask-env-file', variable: 'ENV_FILE')]) {
                    sh 'cp "$ENV_FILE" .env'
                }
            }
        }

        stage('Build') {
            steps {
                sh 'docker compose build'
            }
        }

        stage('Deploy') {
            steps {
                sh 'docker compose up -d'
            }
        }

        stage('Smoke Test') {
            steps {
                sh '''
                    for i in 1 2 3 4 5 6; do
                        if curl -fsS "$APP_URL/health"; then
                            echo "Health check passed"
                            break
                        fi
                        echo "Not ready yet, retrying in 5s..."
                        sleep 5
                        if [ "$i" -eq 6 ]; then exit 1; fi
                    done
                '''
                sh 'curl -fsS "$APP_URL/"'
            }
        }
    }

    post {
        success {
            echo 'Deployed successfully: app is live on port 5000'
        }
        failure {
            sh 'docker logs --tail 50 flask-app || true'
        }
        cleanup {
            sh 'rm -f .env'
        }
    }
}
