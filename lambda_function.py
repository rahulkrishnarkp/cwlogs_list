import boto3
import json
import csv
import os
from datetime import datetime
from io import StringIO
from botocore.exceptions import ClientError, EndpointConnectionError

def lambda_handler(event, context):
    """
    Lambda function to detect CloudWatch log groups across regions
    Outputs ONE simple CSV with: Region, Log Group Name, Size (MB), Size (GB), Retention Period
    
    Configuration via Environment Variables or Event Parameters
    """
    
    # Initialize AWS clients
    s3_client = boto3.client('s3')
    ec2_client = boto3.client('ec2')
    
    # ============================================
    # CONFIGURATION
    # ============================================
    
    # *** CHANGE THIS: Enter your S3 bucket name here ***
    S3_BUCKET = 'YOUR-BUCKET-NAME-HERE'
    
    # (Optional) Folder path inside S3 bucket - e.g., 'reports/cloudwatch' or leave empty ''
    S3_PREFIX = ''
    
    # (Optional) Specific regions to scan - e.g., ['us-east-1', 'eu-west-1'] or None for all regions
    SPECIFIC_REGIONS = None
    
    # (Optional) Custom file name pattern - {timestamp} will be replaced with actual timestamp
    FILE_NAME_PATTERN = 'cloudwatch-logs-{timestamp}.csv'
    
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    
    try:
        # ============================================
        # GET REGIONS TO SCAN
        # ============================================
        
        if SPECIFIC_REGIONS:
            regions = SPECIFIC_REGIONS
            print(f"Scanning specific regions: {regions}")
        else:
            regions_response = ec2_client.describe_regions()
            regions = [region['RegionName'] for region in regions_response['Regions']]
            print(f"Scanning all {len(regions)} regions")
        
        # ============================================
        # COLLECT LOG GROUP DATA FROM ALL REGIONS
        # ============================================
        
        all_log_groups_data = []
        successful_regions = 0
        failed_regions = 0
        
        for region in regions:
            try:
                print(f"Scanning region: {region}")
                logs_client = boto3.client('logs', region_name=region)
                
                region_count = 0
                paginator = logs_client.get_paginator('describe_log_groups')
                
                for page in paginator.paginate():
                    for log_group in page['logGroups']:
                        # Get log group size
                        stored_bytes = log_group.get('storedBytes', 0)
                        size_mb = round(stored_bytes / (1024 * 1024), 2) if stored_bytes else 0
                        size_gb = round(stored_bytes / (1024 * 1024 * 1024), 4) if stored_bytes else 0
                        
                        # Get retention period
                        retention_days = log_group.get('retentionInDays', 'Never Expire')
                        
                        log_group_info = {
                            'Region': region,  # ← ADDED REGION HERE
                            'Log Group Name': log_group['logGroupName'],
                            'Size (MB)': size_mb,
                            'Size (GB)': size_gb,
                            'Retention Period (Days)': retention_days
                        }
                        
                        all_log_groups_data.append(log_group_info)
                        region_count += 1
                
                print(f"✓ {region}: Found {region_count} log groups")
                successful_regions += 1
                
            except EndpointConnectionError:
                print(f"✗ {region}: Region not available or endpoint connection error")
                failed_regions += 1
            except Exception as e:
                print(f"✗ {region}: Error - {str(e)}")
                failed_regions += 1
        
        print(f"\n=== SUMMARY ===")
        print(f"Total log groups collected: {len(all_log_groups_data)}")
        print(f"Successful regions: {successful_regions}")
        print(f"Failed regions: {failed_regions}")
        
        # ============================================
        # SORT BY SIZE (LARGEST FIRST)
        # ============================================
        
        all_log_groups_data.sort(key=lambda x: x['Size (MB)'], reverse=True)
        
        # ============================================
        # CREATE CSV FILE
        # ============================================
        
        csv_buffer = StringIO()
        
        if all_log_groups_data:
            # Updated fieldnames to include Region as first column
            fieldnames = ['Region', 'Log Group Name', 'Size (MB)', 'Size (GB)', 'Retention Period (Days)']
            
            writer = csv.DictWriter(csv_buffer, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_log_groups_data)
        else:
            print("WARNING: No log groups found")
            csv_buffer.write("No log groups found in the specified regions\n")
        
        # ============================================
        # UPLOAD TO S3
        # ============================================
        
        # Generate file name
        file_name = FILE_NAME_PATTERN.replace('{timestamp}', timestamp)
        
        # Construct S3 key with optional prefix
        if S3_PREFIX:
            csv_key = f"{S3_PREFIX.rstrip('/')}/{file_name}"
        else:
            csv_key = file_name
        
        s3_client.put_object(
            Bucket=S3_BUCKET,
            Key=csv_key,
            Body=csv_buffer.getvalue(),
            ContentType='text/csv'
        )
        
        s3_location = f"s3://{S3_BUCKET}/{csv_key}"
        print(f"✓ Report uploaded to {s3_location}")
        
        # ============================================
        # CALCULATE SUMMARY STATISTICS
        # ============================================
        
        total_size_gb = sum(lg['Size (GB)'] for lg in all_log_groups_data)
        total_size_mb = sum(lg['Size (MB)'] for lg in all_log_groups_data)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'CloudWatch log groups report generated successfully',
                'configuration': {
                    's3_bucket': S3_BUCKET,
                    's3_prefix': S3_PREFIX or 'root',
                    'regions_scanned': len(regions),
                    'specific_regions': SPECIFIC_REGIONS or 'all'
                },
                'results': {
                    'total_log_groups': len(all_log_groups_data),
                    'total_size_gb': round(total_size_gb, 4),
                    'total_size_mb': round(total_size_mb, 2),
                    'successful_regions': successful_regions,
                    'failed_regions': failed_regions
                },
                'report_location': s3_location,
                'report_generated_at': datetime.now().isoformat()
            })
        }
        
    except ClientError as e:
        print(f"AWS Client Error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'AWS Client Error',
                'message': str(e)
            })
        }
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        print(traceback.format_exc())
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Unexpected error',
                'message': str(e)
            })
        }