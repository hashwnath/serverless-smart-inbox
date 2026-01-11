# 📧 Serverless Smart Inbox with Real-Time Sentiment Analysis

An intelligent email/message sorting system that routes messages based on mood and urgency using AWS services. Built as an educational project to learn serverless architecture patterns.

![Architecture](https://img.shields.io/badge/Architecture-Serverless-orange)
![AWS](https://img.shields.io/badge/AWS-S3%20|%20Lambda%20|%20SQS%20|%20Comprehend-yellow)
![Python](https://img.shields.io/badge/Python-3.11-blue)

## 🏗️ Architecture

![Architecture Diagram](architecture.png)

## 🎯 What You'll Learn

| Concept | AWS Service | Key Takeaway |
|---------|-------------|--------------|
| Object Storage | S3 | Store files, trigger events on upload |
| Message Queuing | SQS | Decouple services, buffer messages |
| Serverless Compute | Lambda | Run code without managing servers |
| NLP as a Service | Comprehend | AI-powered text analysis |
| Security | IAM | Least-privilege permissions |
| Event-Driven | S3 Notifications | React to file uploads automatically |

## 📁 Project Structure

```
📦 Smart-Inbox/
├── 📄 README.md                    # This file
├── 📄 config.json                  # Project configuration
├── 📁 infrastructure/              # AWS setup scripts
│   ├── setup_s3.py                # Create S3 bucket
│   ├── setup_sqs.py               # Create SQS queues
│   ├── setup_iam.py               # Create IAM role
│   ├── setup_lambda.py            # Deploy Lambda function
│   ├── deploy_all.py              # Master deployment script
│   └── cleanup.py                 # Delete all resources
├── 📁 lambda/                      # Lambda function code
│   └── sentiment_analyzer.py      # Core sentiment analysis logic
├── 📁 tests/                       # Test files
│   ├── sample_messages/           # Example messages
│   │   ├── positive_feedback.txt
│   │   ├── neutral_inquiry.txt
│   │   └── negative_complaint.txt
│   └── test_pipeline.py           # End-to-end pipeline test
└── 📄 visualize_results.py        # Dashboard to view results
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- AWS CLI installed and configured
- AWS account with credits
- `boto3` library installed

### 1. Install Dependencies

```bash
pip install boto3
```

### 2. Configure AWS Credentials

Your AWS profile should already be configured. Verify with:

```bash
aws sts get-caller-identity --profile smart-inbox
```

### 3. Deploy Infrastructure

```bash
cd infrastructure
python deploy_all.py
```

This will create:
- S3 bucket: `your-unique-bucket-name`
- 3 SQS queues (positive, neutral, negative)
- IAM role with necessary permissions
- Lambda function with S3 trigger

### 4. Test the System

```bash
cd tests
python test_pipeline.py
```

### 5. View Results

```bash
python ../visualize_results.py
```

## 📖 Detailed Walkthrough

### Step 1: S3 Bucket (The Inbox)

**File:** `infrastructure/setup_s3.py`

Amazon S3 acts as our inbox where messages land. Key concepts:
- **Bucket**: Container for objects (like a folder)
- **Event Notifications**: Trigger Lambda on file upload
- **Versioning**: Track changes to objects

```python
# Creating a bucket with versioning
s3_client.create_bucket(Bucket='my-bucket')
s3_client.put_bucket_versioning(
    Bucket='my-bucket',
    VersioningConfiguration={'Status': 'Enabled'}
)
```

### Step 2: SQS Queues (Message Routing)

**File:** `infrastructure/setup_sqs.py`

SQS queues act as buffers for categorized messages:
- **POSITIVE**: Happy messages → can trigger thank-you emails
- **NEUTRAL**: General inquiries → normal processing
- **NEGATIVE**: Complaints → urgent alerts

```python
# Creating a queue with custom settings
sqs_client.create_queue(
    QueueName='my-queue',
    Attributes={
        'VisibilityTimeout': '30',  # Time before message reappears
        'MessageRetentionPeriod': '345600'  # 4 days
    }
)
```

### Step 3: IAM Role (Security)

**File:** `infrastructure/setup_iam.py`

The Lambda function needs permission to access other services. We follow the **least privilege principle**:

```python
# Only grant what's needed
{
    "Effect": "Allow",
    "Action": ["s3:GetObject"],  # Only read
    "Resource": "arn:aws:s3:::bucket/inbox/*"  # Only inbox folder
}
```

### Step 4: Lambda Function (The Brain)

**File:** `lambda/sentiment_analyzer.py`

The Lambda function:
1. Triggers on S3 upload
2. Reads message content
3. Calls Comprehend API
4. Routes to appropriate queue

```python
def lambda_handler(event, context):
    # Get file info from S3 event
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']
    
    # Read and analyze
    content = read_from_s3(bucket, key)
    sentiment = comprehend.detect_sentiment(Text=content)
    
    # Route based on sentiment
    send_to_queue(sentiment['Sentiment'], content)
```

### Step 5: Comprehend (NLP Magic)

Amazon Comprehend analyzes text and returns:
- **Sentiment**: POSITIVE, NEGATIVE, NEUTRAL, or MIXED
- **Confidence Scores**: Probability for each sentiment

```python
response = comprehend.detect_sentiment(
    Text="I love this product!",
    LanguageCode='en'
)
# Returns: {'Sentiment': 'POSITIVE', 'SentimentScore': {'Positive': 0.99, ...}}
```

## 💰 Cost Breakdown

| Service | Free Tier | Our Usage | Est. Cost |
|---------|-----------|-----------|-----------|
| S3 | 5GB storage | < 1MB | $0.00 |
| Lambda | 1M requests | < 100 | $0.00 |
| SQS | 1M requests | < 100 | $0.00 |
| Comprehend | None | ~10-100 calls | $0.10-1.50 |

**Total: ~$0.20-1.80** for testing

## 🧹 Cleanup

When done, delete all resources to avoid charges:

```bash
cd infrastructure
python cleanup.py
```

Type `DELETE` to confirm.

## 🔧 Troubleshooting

### Lambda not triggering?
1. Check S3 event notification: AWS Console → S3 → Bucket → Properties → Event notifications
2. Verify Lambda permissions for S3

### Messages not in queues?
1. Check Lambda logs: AWS Console → Lambda → Function → Monitor → Logs
2. Verify IAM role has SQS permissions

### Comprehend errors?
1. Ensure IAM role includes `comprehend:DetectSentiment`
2. Check text is less than 5000 bytes

## 📚 Resources

- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [Amazon Comprehend Guide](https://docs.aws.amazon.com/comprehend/)
- [S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/NotificationHowTo.html)
- [SQS Developer Guide](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/)

## 🎓 Educational Extensions

Try these modifications to learn more:

1. **Add Dead Letter Queues**: Handle failed messages
2. **Multi-language Support**: Use `detect_dominant_language` first
3. **Email Notifications**: Trigger SNS on negative sentiment
4. **Dashboard**: Build a web UI with Flask/Streamlit
5. **Auto-responses**: Generate replies using Amazon Bedrock

---

Made with ❤️ for learning AWS serverless architecture
