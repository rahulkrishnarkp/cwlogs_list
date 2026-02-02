# CloudWatch Log Groups Reporter

Generate a CSV report of all CloudWatch Log Groups across AWS regions with their sizes and retention periods.

## 📊 What It Does

Scans CloudWatch Log Groups across all (or specific) AWS regions and generates a CSV report with:
- Region
- Log Group Name
- Size (MB)
- Size (GB)  
- Retention Period (Days)

Report is sorted by size (largest first) and saved to S3.

---

## 🚀 Quick Setup

### 1. Prerequisites
- AWS Account
- S3 bucket created
- IAM permissions (see below)

### 2. Deploy Lambda

**Lambda Settings:**
- **Runtime:** Python 3.11 or later
- **Handler:** `lambda_function.lambda_handler`
- **Timeout:** 15 minutes (900 seconds)
- **Memory:** 512 MB

### 3. Configure the Code

Open `lambda_function.py` and edit the CONFIGURATION section (around line 21):

```python
# *** CHANGE THIS: Enter your S3 bucket name here ***
S3_BUCKET = 'YOUR-BUCKET-NAME-HERE'

# (Optional) Folder path inside S3 bucket
S3_PREFIX = ''

# (Optional) Specific regions to scan - None = all regions
SPECIFIC_REGIONS = None

# (Optional) Custom file name pattern
FILE_NAME_PATTERN = 'cloudwatch-logs-{timestamp}.csv'
```

**Required:** Change `S3_BUCKET` to your bucket name

**Optional:** Customize other settings if needed

### 4. Set IAM Permissions

Attach this policy to your Lambda execution role:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": "logs:DescribeLogGroups",
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": "ec2:DescribeRegions",
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:PutObject",
                "s3:PutObjectAcl"
            ],
            "Resource": "arn:aws:s3:::YOUR-BUCKET-NAME/*"
        }
    ]
}
```

⚠️ Replace `YOUR-BUCKET-NAME` with your actual bucket name

### 5. Test

Create a test event with empty JSON:
```json
{}
```

Click **Test** and check your S3 bucket for the CSV file!

---

## ⚙️ Configuration Examples

### Scan All Regions (Default)
```python
S3_BUCKET = 'my-cloudwatch-reports'
SPECIFIC_REGIONS = None
```

### Scan Specific Regions Only
```python
S3_BUCKET = 'my-cloudwatch-reports'
SPECIFIC_REGIONS = ['us-east-1', 'us-west-2', 'eu-west-1']
```

### Organized with Folders
```python
S3_BUCKET = 'my-cloudwatch-reports'
S3_PREFIX = 'monthly-reports/2026-02'
```

### Custom File Name
```python
S3_BUCKET = 'my-cloudwatch-reports'
FILE_NAME_PATTERN = 'log-audit-{timestamp}.csv'
```

---

## 📄 Output

**File:** `cloudwatch-logs-20260202-153045.csv`

**Location:** `s3://your-bucket-name/cloudwatch-logs-20260202-153045.csv`

**Format:**
```csv
Region,Log Group Name,Size (MB),Size (GB),Retention Period (Days)
us-east-1,/aws/eks/test-eks/cluster,1243.11,1.214,Never Expire
us-east-1,aws-controltower/CloudTrailLogs,194.18,0.1896,14
us-west-2,/aws/containerinsights/test-eks/performance,99.82,0.0975,Never Expire
us-east-1,RDSOSMetrics,41.54,0.0406,30
eu-west-1,/aws/lambda/baseline-overrides-q6fh8,34.89,0.0341,3653
us-east-1,/ecs/test-task,12.57,0.0123,Never Expire
```

Sorted by size (largest first) - **now with region identification!**

---

## 🔄 Automation

### Manual Run
Click **Test** in Lambda console

### Scheduled Run (EventBridge)
- Schedule: `cron(0 9 1 * ? *)` (monthly on 1st at 9 AM UTC)
- Target: Your Lambda function
- Input: `{}`

---

## 🛠️ Troubleshooting

**Error: Access Denied to S3**
- Check IAM permissions
- Verify bucket name in code matches actual bucket

**Error: Timeout**
- Increase Lambda timeout to 15 minutes (900 seconds)

**No log groups found**
- Check IAM has `logs:DescribeLogGroups` permission
- Verify regions being scanned

**Some regions failed**
- Normal - some regions may be disabled or unavailable
- Function continues with other regions

---

## 📝 Features

✅ Multi-region scanning with **region identification**  
✅ No external dependencies  
✅ Simple configuration  
✅ Sorted by size  
✅ Error handling  
✅ Production-ready  

---

## 📈 Use Cases

- **Cost optimization:** Identify largest log groups for cleanup
- **Compliance auditing:** Check retention policies across regions
- **Capacity planning:** Track log growth trends
- **Multi-region visibility:** See all logs in one report with region info

---

## 🔒 Security Notes

- Function only needs read access to CloudWatch Logs
- S3 write access limited to specific bucket
- No sensitive data logged
- All AWS API calls use IAM role credentials