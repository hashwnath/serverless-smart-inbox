"""
📊 Visualize Smart Inbox Results
=================================

This script provides a dashboard view of the Smart Inbox system:
- Queue message counts
- Recent message analysis
- Sentiment distribution
"""

import boto3
import json
from datetime import datetime

# Configuration
AWS_PROFILE = "smart-inbox"
AWS_REGION = "us-east-1"
ACCOUNT_ID = "575108947599"
BUCKET_NAME = "antigravity-smart-inbox-575108947599"


def get_queue_stats():
    """
    Gets message count statistics from all queues.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    queues = {
        'positive': 'smart-inbox-positive-messages',
        'neutral': 'smart-inbox-neutral-messages',
        'negative': 'smart-inbox-negative-messages'
    }
    
    stats = {}
    
    for sentiment, queue_name in queues.items():
        try:
            response = sqs_client.get_queue_url(QueueName=queue_name)
            queue_url = response['QueueUrl']
            
            attrs = sqs_client.get_queue_attributes(
                QueueUrl=queue_url,
                AttributeNames=[
                    'ApproximateNumberOfMessages',
                    'ApproximateNumberOfMessagesNotVisible',
                    'ApproximateNumberOfMessagesDelayed'
                ]
            )
            
            stats[sentiment] = {
                'available': int(attrs['Attributes']['ApproximateNumberOfMessages']),
                'in_flight': int(attrs['Attributes']['ApproximateNumberOfMessagesNotVisible']),
                'delayed': int(attrs['Attributes']['ApproximateNumberOfMessagesDelayed'])
            }
            
        except Exception as e:
            stats[sentiment] = {'error': str(e)}
    
    return stats


def get_s3_stats():
    """
    Gets object count statistics from S3 bucket.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    s3_client = session.client('s3')
    
    stats = {'inbox': 0, 'processed': 0}
    
    for prefix in ['inbox/', 'processed/']:
        try:
            response = s3_client.list_objects_v2(
                Bucket=BUCKET_NAME,
                Prefix=prefix
            )
            # Subtract 1 for the folder marker object
            count = len(response.get('Contents', [])) - 1
            stats[prefix.rstrip('/')] = max(0, count)
        except Exception as e:
            stats[prefix.rstrip('/')] = f"Error: {e}"
    
    return stats


def print_dashboard():
    """
    Prints a text-based dashboard of system status.
    """
    print("\n")
    print("╔" + "═"*58 + "╗")
    print("║" + " 📊 SMART INBOX DASHBOARD ".center(58) + "║")
    print("║" + f" {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ".center(58) + "║")
    print("╠" + "═"*58 + "╣")
    
    # Queue Statistics
    queue_stats = get_queue_stats()
    
    print("║" + " 📬 SQS QUEUES ".center(58) + "║")
    print("╟" + "─"*58 + "╢")
    
    total = 0
    for sentiment, emoji in [('positive', '😊'), ('neutral', '😐'), ('negative', '😠')]:
        stats = queue_stats.get(sentiment, {})
        if 'error' in stats:
            line = f"  {emoji} {sentiment.upper()}: Error - {stats['error'][:30]}"
        else:
            count = stats.get('available', 0)
            total += count
            bar_length = min(count * 2, 30)
            bar = "█" * bar_length + "░" * (30 - bar_length)
            line = f"  {emoji} {sentiment.upper():<10} [{bar}] {count:>3}"
        print("║" + line.ljust(58) + "║")
    
    print("╟" + "─"*58 + "╢")
    print("║" + f"  Total messages in queues: {total}".ljust(58) + "║")
    
    # S3 Statistics
    s3_stats = get_s3_stats()
    
    print("╠" + "═"*58 + "╣")
    print("║" + " 📦 S3 BUCKET ".center(58) + "║")
    print("╟" + "─"*58 + "╢")
    print("║" + f"  📥 Inbox (pending):     {s3_stats.get('inbox', 0)}".ljust(58) + "║")
    print("║" + f"  📁 Processed (archived): {s3_stats.get('processed', 0)}".ljust(58) + "║")
    
    # System Info
    print("╠" + "═"*58 + "╣")
    print("║" + " ⚙️  SYSTEM INFO ".center(58) + "║")
    print("╟" + "─"*58 + "╢")
    print("║" + f"  Region: {AWS_REGION}".ljust(58) + "║")
    print("║" + f"  Bucket: {BUCKET_NAME}".ljust(58) + "║")
    print("║" + f"  Lambda: smart-inbox-sentiment-analyzer".ljust(58) + "║")
    
    print("╚" + "═"*58 + "╝")


def view_recent_messages(queue_name: str = 'smart-inbox-positive-messages', count: int = 5):
    """
    Views recent messages from a specific queue.
    """
    session = boto3.Session(profile_name=AWS_PROFILE, region_name=AWS_REGION)
    sqs_client = session.client('sqs')
    
    print(f"\n📧 Recent messages from {queue_name}:")
    print("="*60)
    
    try:
        response = sqs_client.get_queue_url(QueueName=queue_name)
        queue_url = response['QueueUrl']
        
        recv_response = sqs_client.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=min(count, 10),
            VisibilityTimeout=5,
            WaitTimeSeconds=2
        )
        
        messages = recv_response.get('Messages', [])
        
        if not messages:
            print("  No messages available")
            return
        
        for i, msg in enumerate(messages, 1):
            body = json.loads(msg['Body'])
            print(f"\n  {i}. Source: {body['metadata']['source']}")
            print(f"     Processed: {body['metadata']['processed_at']}")
            print(f"     Sentiment: {body['sentiment']['detected']}")
            print(f"     Content: {body['content'][:100]}...")
            
    except Exception as e:
        print(f"  Error: {e}")


def main():
    """
    Main dashboard function.
    """
    print_dashboard()
    
    # Show option to view messages
    print("\nOptions:")
    print("  1. View positive messages")
    print("  2. View neutral messages")
    print("  3. View negative messages")
    print("  4. Refresh dashboard")
    print("  5. Exit")
    
    try:
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == '1':
            view_recent_messages('smart-inbox-positive-messages')
        elif choice == '2':
            view_recent_messages('smart-inbox-neutral-messages')
        elif choice == '3':
            view_recent_messages('smart-inbox-negative-messages')
        elif choice == '4':
            main()
        elif choice == '5':
            print("\nGoodbye! 👋")
            return
        else:
            print("\nInvalid choice")
            
    except KeyboardInterrupt:
        print("\n\nExiting...")


if __name__ == "__main__":
    main()
