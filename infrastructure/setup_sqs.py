"""
📬 Step 2: Create SQS Queues for Message Routing
=================================================

EDUCATIONAL NOTES:
------------------
Amazon SQS (Simple Queue Service) is a fully managed message queuing service.
Think of it like a mailroom that holds messages until they're processed.

Key Concepts:
- Queue: A buffer that stores messages waiting to be processed
- Message: The data sent between services (up to 256KB)
- Visibility Timeout: Time a message is hidden after being received
- Dead Letter Queue (DLQ): Where failed messages go for investigation

Why SQS in our Smart Inbox?
- Decouples the sentiment analysis from downstream processing
- Messages can be processed asynchronously at different rates
- Each sentiment (positive/neutral/negative) has its own queue
- Enables different handling strategies per sentiment type

Queue Structure:
- positive-messages → For happy customers, can trigger thank-you emails
- neutral-messages  → For general inquiries, normal processing
- negative-messages → For complaints, can trigger urgent alerts
"""

import boto3
import json
from botocore.exceptions import ClientError

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"

QUEUES = {
    "positive": "smart-inbox-positive-messages",
    "neutral": "smart-inbox-neutral-messages",
    "negative": "smart-inbox-negative-messages"
}

# Store queue URLs for later use
queue_urls = {}


def create_sqs_queue(queue_name: str, sentiment_type: str) -> str:
    """
    Creates an SQS queue with appropriate settings.
    
    Args:
        queue_name: The name for the queue
        sentiment_type: The sentiment category (positive/neutral/negative)
    
    Returns:
        str: The queue URL if successful, None otherwise
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    # Queue attributes
    # - VisibilityTimeout: 30 seconds (time to process before message reappears)
    # - MessageRetentionPeriod: 4 days (how long to keep unprocessed messages)
    # - ReceiveMessageWaitTimeSeconds: 20 seconds (long polling for efficiency)
    attributes = {
        'VisibilityTimeout': '30',
        'MessageRetentionPeriod': '345600',  # 4 days in seconds
        'ReceiveMessageWaitTimeSeconds': '20',  # Enable long polling
    }
    
    # For negative sentiment, we want faster processing (higher priority)
    if sentiment_type == "negative":
        attributes['VisibilityTimeout'] = '10'  # Faster retry for urgent messages
    
    try:
        response = sqs_client.create_queue(
            QueueName=queue_name,
            Attributes=attributes,
            tags={
                'Project': 'SmartInbox',
                'SentimentType': sentiment_type,
                'Environment': 'Development'
            }
        )
        
        queue_url = response['QueueUrl']
        print(f"✅ Created queue: {queue_name}")
        print(f"   URL: {queue_url}")
        
        return queue_url
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'QueueAlreadyExists':
            # Queue exists, get its URL
            try:
                response = sqs_client.get_queue_url(QueueName=queue_name)
                queue_url = response['QueueUrl']
                print(f"ℹ️  Queue {queue_name} already exists")
                print(f"   URL: {queue_url}")
                return queue_url
            except:
                pass
        print(f"❌ Error creating queue {queue_name}: {e}")
        return None


def get_queue_arn(queue_url: str) -> str:
    """
    Gets the ARN for a queue (needed for IAM policies).
    
    ARN = Amazon Resource Name, a unique identifier for AWS resources.
    Format: arn:aws:sqs:region:account-id:queue-name
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    try:
        response = sqs_client.get_queue_attributes(
            QueueUrl=queue_url,
            AttributeNames=['QueueArn']
        )
        return response['Attributes']['QueueArn']
    except ClientError as e:
        print(f"❌ Error getting queue ARN: {e}")
        return None


def save_queue_config(queue_data: dict):
    """
    Saves queue URLs and ARNs to a config file for use by other scripts.
    """
    config_path = "../queue_config.json"
    
    with open(config_path, 'w') as f:
        json.dump(queue_data, f, indent=2)
    
    print(f"\n📄 Saved queue configuration to {config_path}")


def main():
    """Main function to set up SQS infrastructure."""
    print("\n" + "="*60)
    print("🚀 STEP 2: Setting up SQS Queues for Message Routing")
    print("="*60 + "\n")
    
    queue_config = {}
    
    for sentiment_type, queue_name in QUEUES.items():
        print(f"\n📬 Creating {sentiment_type.upper()} messages queue...")
        
        queue_url = create_sqs_queue(queue_name, sentiment_type)
        
        if queue_url:
            queue_arn = get_queue_arn(queue_url)
            queue_config[sentiment_type] = {
                'name': queue_name,
                'url': queue_url,
                'arn': queue_arn
            }
        else:
            print(f"\n❌ Failed to create {sentiment_type} queue. Exiting.")
            return False
    
    # Save configuration
    save_queue_config(queue_config)
    
    print("\n" + "="*60)
    print("✅ SQS SETUP COMPLETE!")
    print("="*60)
    print("""
    Summary:
    --------
    📬 Created 3 SQS queues for sentiment-based routing:
    
    😊 POSITIVE → Compliments, thank-yous, positive feedback
       Queue: smart-inbox-positive-messages
       
    😐 NEUTRAL  → General inquiries, questions, information requests
       Queue: smart-inbox-neutral-messages
       
    😠 NEGATIVE → Complaints, urgent issues, negative feedback
       Queue: smart-inbox-negative-messages
       (Faster visibility timeout for priority handling)
    
    Next Step: Run setup_iam.py to create Lambda execution role
    """)
    
    return True


if __name__ == "__main__":
    main()
