"""
🚀 Step 4: Deploy Lambda Function
==================================

EDUCATIONAL NOTES:
------------------
AWS Lambda is a serverless compute service that runs code in response to events.
You don't manage servers - AWS handles all infrastructure.

Key Concepts:
- Deployment Package: ZIP file containing your code
- Handler: The function AWS invokes (file.function format)
- Runtime: The language/version (e.g., python3.11)
- Memory: 128MB-10GB (also affects CPU allocation)
- Timeout: Max execution time (up to 15 minutes)
- Environment Variables: Configuration without code changes

Deployment Process:
1. Create ZIP package of Lambda code
2. Upload to Lambda service
3. Configure environment variables
4. Set up S3 trigger notification
"""

import boto3
import json
import zipfile
import os
import time
from botocore.exceptions import ClientError

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
AWS_ACCOUNT_ID = "575108947599"

FUNCTION_NAME = "smart-inbox-sentiment-analyzer"
ROLE_ARN = f"arn:aws:iam::{AWS_ACCOUNT_ID}:role/smart-inbox-lambda-role"
HANDLER = "sentiment_analyzer.lambda_handler"
RUNTIME = "python3.11"
TIMEOUT = 60  # seconds
MEMORY_SIZE = 256  # MB

BUCKET_NAME = "antigravity-smart-inbox-575108947599"

# Environment variables for Lambda
ENV_VARS = {
    'ACCOUNT_ID': AWS_ACCOUNT_ID,
    'AWS_REGION': AWS_REGION,
    'SQS_POSITIVE_URL': f'https://sqs.{AWS_REGION}.amazonaws.com/{AWS_ACCOUNT_ID}/smart-inbox-positive-messages',
    'SQS_NEGATIVE_URL': f'https://sqs.{AWS_REGION}.amazonaws.com/{AWS_ACCOUNT_ID}/smart-inbox-negative-messages',
    'SQS_NEUTRAL_URL': f'https://sqs.{AWS_REGION}.amazonaws.com/{AWS_ACCOUNT_ID}/smart-inbox-neutral-messages'
}


def create_deployment_package():
    """
    Creates a ZIP file containing the Lambda code.
    
    For simple functions, we just zip the .py file.
    For dependencies, you'd include a 'package' folder with pip packages.
    """
    zip_path = "lambda_package.zip"
    lambda_file = "../lambda/sentiment_analyzer.py"
    
    print("📦 Creating deployment package...")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Get the absolute path and add to zip with just the filename
        abs_path = os.path.abspath(lambda_file)
        zf.write(abs_path, 'sentiment_analyzer.py')
    
    # Read the zip file as bytes
    with open(zip_path, 'rb') as f:
        zip_bytes = f.read()
    
    print(f"✅ Created {zip_path} ({len(zip_bytes)} bytes)")
    
    return zip_bytes


def create_lambda_function(zip_bytes):
    """
    Creates the Lambda function with the deployment package.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    lambda_client = session.client('lambda')
    
    try:
        response = lambda_client.create_function(
            FunctionName=FUNCTION_NAME,
            Runtime=RUNTIME,
            Role=ROLE_ARN,
            Handler=HANDLER,
            Code={'ZipFile': zip_bytes},
            Description='Smart Inbox - Sentiment analysis and message routing',
            Timeout=TIMEOUT,
            MemorySize=MEMORY_SIZE,
            Environment={'Variables': ENV_VARS},
            Tags={
                'Project': 'SmartInbox',
                'Environment': 'Development'
            }
        )
        
        function_arn = response['FunctionArn']
        print(f"✅ Created Lambda function: {FUNCTION_NAME}")
        print(f"   ARN: {function_arn}")
        
        return function_arn
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ResourceConflictException':
            # Function exists, update it
            print(f"ℹ️  Function {FUNCTION_NAME} exists, updating...")
            return update_lambda_function(lambda_client, zip_bytes)
        print(f"❌ Error creating function: {e}")
        return None


def update_lambda_function(lambda_client, zip_bytes):
    """
    Updates an existing Lambda function with new code.
    """
    try:
        # Update code
        lambda_client.update_function_code(
            FunctionName=FUNCTION_NAME,
            ZipFile=zip_bytes
        )
        print("✅ Updated function code")
        
        # Wait for update to complete
        time.sleep(5)
        
        # Update configuration
        lambda_client.update_function_configuration(
            FunctionName=FUNCTION_NAME,
            Handler=HANDLER,
            Timeout=TIMEOUT,
            MemorySize=MEMORY_SIZE,
            Environment={'Variables': ENV_VARS}
        )
        print("✅ Updated function configuration")
        
        # Get function ARN
        response = lambda_client.get_function(FunctionName=FUNCTION_NAME)
        return response['Configuration']['FunctionArn']
        
    except ClientError as e:
        print(f"❌ Error updating function: {e}")
        return None


def add_s3_permission(function_arn):
    """
    Adds permission for S3 to invoke the Lambda function.
    
    This is a resource-based policy that allows the S3 bucket
    to trigger our Lambda function.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    lambda_client = session.client('lambda')
    
    try:
        lambda_client.add_permission(
            FunctionName=FUNCTION_NAME,
            StatementId='S3InvokeFunction',
            Action='lambda:InvokeFunction',
            Principal='s3.amazonaws.com',
            SourceArn=f'arn:aws:s3:::{BUCKET_NAME}',
            SourceAccount=AWS_ACCOUNT_ID
        )
        print("✅ Added S3 invoke permission to Lambda")
        return True
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ResourceConflictException':
            print("ℹ️  S3 permission already exists")
            return True
        print(f"❌ Error adding permission: {e}")
        return False


def configure_s3_trigger(function_arn):
    """
    Configures S3 bucket to trigger Lambda on object creation.
    
    We only trigger on:
    - PUT events (new files)
    - Objects in 'inbox/' prefix
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    notification_config = {
        'LambdaFunctionConfigurations': [
            {
                'Id': 'SmartInboxTrigger',
                'LambdaFunctionArn': function_arn,
                'Events': ['s3:ObjectCreated:*'],
                'Filter': {
                    'Key': {
                        'FilterRules': [
                            {
                                'Name': 'prefix',
                                'Value': 'inbox/'
                            }
                        ]
                    }
                }
            }
        ]
    }
    
    try:
        s3_client.put_bucket_notification_configuration(
            Bucket=BUCKET_NAME,
            NotificationConfiguration=notification_config
        )
        print("✅ Configured S3 trigger for inbox/ folder")
        return True
        
    except ClientError as e:
        print(f"❌ Error configuring S3 trigger: {e}")
        return False


def save_function_config(function_arn):
    """
    Saves Lambda function details for reference.
    """
    config = {
        'function_name': FUNCTION_NAME,
        'function_arn': function_arn,
        'runtime': RUNTIME,
        'handler': HANDLER,
        'timeout': TIMEOUT,
        'memory': MEMORY_SIZE
    }
    
    config_path = "../function_config.json"
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n📄 Saved function configuration to {config_path}")


def main():
    """Main function to deploy Lambda."""
    print("\n" + "="*60)
    print("🚀 STEP 4: Deploying Lambda Function")
    print("="*60 + "\n")
    
    # Step 1: Create deployment package
    zip_bytes = create_deployment_package()
    
    # Step 2: Create/update Lambda function
    print("\n⚡ Creating Lambda function...")
    function_arn = create_lambda_function(zip_bytes)
    
    if not function_arn:
        print("\n❌ Failed to create Lambda. Exiting.")
        return False
    
    # Wait for function to be active
    print("\n⏳ Waiting for function to be active...")
    time.sleep(5)
    
    # Step 3: Add S3 permission
    print("\n🔐 Adding S3 invoke permission...")
    if not add_s3_permission(function_arn):
        print("\n⚠️ Warning: Could not add S3 permission")
    
    # Step 4: Configure S3 trigger
    print("\n🔗 Configuring S3 event trigger...")
    if not configure_s3_trigger(function_arn):
        print("\n⚠️ Warning: Could not configure S3 trigger")
    
    # Step 5: Save configuration
    save_function_config(function_arn)
    
    # Cleanup
    if os.path.exists("lambda_package.zip"):
        os.remove("lambda_package.zip")
    
    print("\n" + "="*60)
    print("✅ LAMBDA DEPLOYMENT COMPLETE!")
    print("="*60)
    print(f"""
    Summary:
    --------
    ⚡ Function: {FUNCTION_NAME}
    🐍 Runtime: {RUNTIME}
    💾 Memory: {MEMORY_SIZE} MB
    ⏱️ Timeout: {TIMEOUT} seconds
    
    Trigger Configuration:
    📦 Bucket: {BUCKET_NAME}
    📂 Prefix: inbox/
    
    How it works:
    1. Upload a text file to s3://{BUCKET_NAME}/inbox/
    2. Lambda automatically triggers
    3. Comprehend analyzes the message sentiment
    4. Message is routed to the appropriate SQS queue
    5. Original file is moved to processed/
    
    Next Step: Run test_pipeline.py to test the complete system
    """)
    
    return True


if __name__ == "__main__":
    main()
