# Project 4: AWS Backup, Disaster Recovery and Business Continuity

Student Management System (Flask + MySQL) deployed on AWS and protected with snapshots, AMIs, AWS Backup, a cross-Region copy and monitoring.

Region: Mumbai (ap-south-1). Copy region: Singapore (ap-southeast-1). Everything was done on a Free Tier account.

---

## 1. Aim of the project

A company wants to protect its business data and get its application back when an AWS resource or a whole Availability Zone fails. In this project I deployed a small Flask application and then set up backups, restore steps and alerts for every part of it (server, disk, shared storage, files and database). After that I broke things on purpose and recovered them.

## 2. Architecture

![Architecture](architecture.png)

How it works:

- The user opens the app through the Internet Gateway on port 5000.
- The Flask app runs on EC2 with Gunicorn as a systemd service, so it starts again after a reboot.
- The app saves student records in RDS MySQL, which sits in private subnets and is not public.
- EBS holds local data (`/data`). EFS is shared storage mounted on two EC2 instances. S3 keeps exported files with versioning.
- AWS Backup takes backups of EC2, EBS, EFS and RDS into a vault, and a copy goes to Singapore.
- CloudWatch, EventBridge and SNS send me email alerts. CloudTrail keeps the audit log.

## 3. Services used

| Category | Services |
|---|---|
| Compute | EC2, AMI |
| Block storage | EBS |
| Shared storage | EFS |
| Object storage | S3 (versioning, lifecycle rule) |
| Database | RDS MySQL |
| Backup | AWS Backup, Data Lifecycle Manager |
| Recovery | EBS snapshots, RDS snapshots, AMIs |
| Networking | VPC, public and private subnets, Internet Gateway, security groups, S3 gateway endpoint |
| Monitoring | CloudWatch, EventBridge |
| Audit | CloudTrail |
| Security | IAM role for EC2, encryption with AWS managed KMS keys |
| Notification | SNS |

NAT Gateway was not used because it costs money even when idle, and nothing in the private subnets needs internet access.

## 4. Application

- Python Flask app with MySQL (`mysql-connector-python`), run with Gunicorn
- Database name `student_db`, table `students` (created by `database.sql`)
- Settings are read from a `.env` file (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `SECRET_KEY`). The file is in `.gitignore` and is never uploaded.

## 5. Implementation

### 5.1 Network (VPC)

I created `sms-vpc` (10.0.0.0/16) with 2 public and 2 private subnets in two Availability Zones, an Internet Gateway and an S3 gateway endpoint.

Security groups:

| Group | Inbound rule |
|---|---|
| sms-app-sg | SSH 22 and TCP 5000 from my IP only |
| sms-efs-sg | NFS 2049 from sms-app-sg |
| sms-rds-sg | MySQL 3306 from sms-app-sg |

Screenshots: `02-vpc-subnets.png`, `03-route-tables.png`, `04-security-groups.png`

![VPC](../screenshots/02-vpc-subnets.png)
![Security groups](../screenshots/04-security-groups.png)

### 5.2 Step 1: Application on EC2

Amazon Linux 2023, t2/t3.micro, in a public subnet, with an IAM role (`sms-ec2-role`) for S3 access. I cloned the repo, made a virtual environment, installed the requirements, created `.env` and ran the app with Gunicorn as a service called `sms`.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl enable --now sms
```

![EC2](../screenshots/05-ec2-instance.png)
![App running](../screenshots/07-app-running.png)
![Service status](../screenshots/08-service-status.png)

### 5.3 Step 2: EBS volume

A 5 GiB encrypted gp3 volume in the same AZ as the instance. I formatted it with xfs, mounted it on `/data` and added it to `/etc/fstab` with `nofail`.

![EBS mounted](../screenshots/10-ebs-mounted.png)

### 5.4 Step 3: EFS on two instances

An encrypted EFS file system (`sms-efs`) with a mount target in each AZ, using `sms-efs-sg`. I mounted it on both servers at `/mnt/efs`. A file written on one server showed up on the other, so the storage is really shared.

```bash
sudo mount -t efs -o tls <file-system-id>:/ /mnt/efs
```

![EFS](../screenshots/11-efs-filesystem.png)
![EFS shared files](../screenshots/12-efs-shared-files.png)

### 5.5 Step 4: S3

A private bucket with versioning on and encryption (SSE-S3). I exported the database with `mysqldump` and uploaded it.

![S3](../screenshots/13-s3-bucket.png)

### 5.6 Step 5: RDS MySQL

`sms-db`, MySQL 8, db.t3.micro, 20 GB, single-AZ, public access off, in a DB subnet group with the two private subnets, encryption on and 7 days automated backup retention. I imported `database.sql` and pointed the app to the RDS endpoint.

![RDS](../screenshots/06-rds-details.png)

### 5.7 Step 6: Automated EBS snapshots

Data Lifecycle Manager policy: every 24 hours for volumes tagged `Backup = true`, keep 2 snapshots.

![Lifecycle Manager](../screenshots/14-lifecycle-manager.png)
![Snapshots](../screenshots/15-ebs-snapshots.png)

### 5.8 Step 7: AMI

I created `sms-app-ami-v1` from the working server. It contains the app, the Python environment, the `.env` file and the systemd service, so a new instance starts the app by itself.

![AMI](../screenshots/16-ami.png)

### 5.9 Steps 8 and 9: AWS Backup plan, vault and retention

- Vault: `sms-backup-vault` (encrypted with the AWS Backup key)
- Plan: `sms-daily-plan`, rule `daily-rule`, daily, retention 7 days
- Resources: EC2 instance, EBS volume, EFS file system, RDS database
- I also ran on-demand backups so I did not have to wait a day

![Vault](../screenshots/19-backup-vault.png)
![Plan](../screenshots/20-backup-plan.png)
![Jobs](../screenshots/21-backup-jobs.png)

### 5.10 Step 10: S3 versioning and lifecycle

Versioning is enabled. I uploaded the same file twice and could see both versions with "Show versions". The lifecycle rule `sms-lifecycle` moves current files to Standard-IA after 30 days, deletes old versions after 30 days and removes expired delete markers and incomplete uploads.

![Versioning](../screenshots/17-s3-versioning.png)
![Lifecycle rule](../screenshots/18-s3-lifecycle-rule.png)

### 5.11 Step 11: Cross-Region copy

I copied a recovery point from the Mumbai vault to the default vault in Singapore, with 7 days retention. The copy job finished as Completed and the recovery point is visible in Singapore. Cross-Region copies protect me if the whole Mumbai Region has a problem.

![Copy job](../screenshots/22-copy-job.png)
![Singapore vault](../screenshots/23-singapore-vault.png)

### 5.12 Step 14: Monitoring and notifications

- SNS topic `sms-backup-alerts` with my email subscribed and confirmed
- EventBridge rule that sends backup, copy and restore job state changes (completed, failed, aborted, expired) to SNS
- CloudWatch alarms: EC2 status check failed, EC2 CPU above 70 percent, and a backup alarm
- CloudTrail event history to check who did what (CreateSnapshot, StartBackupJob, TerminateInstances, DeleteDBInstance)

![SNS](../screenshots/24-sns-subscription.png)
![EventBridge](../screenshots/25-eventbridge-rule.png)
![Alert email](../screenshots/26-alert-email.png)
![Alarms](../screenshots/27-cloudwatch-alarms.png)
![CloudTrail](../screenshots/28-cloudtrail-events.png)

---

## 6. Disaster recovery tests

### Test 1: EC2 instance fails (step 12)

1. Terminated `sms-app-server-1`. The app stopped working and the CloudWatch status alarm went to ALARM and sent an email.
2. Launched a new instance from `sms-app-ami-v1` in the same VPC, subnet and security group, with the same IAM role.
3. The `sms` service started on its own and the app showed all students again, because the data is in RDS.

Recovery time: **___ minutes** (fill in)

![Terminated](../screenshots/29-ec2-terminated.png)
![Alarm](../screenshots/30-alarm-triggered.png)
![Restored app](../screenshots/32-ec2-restored-app.png)

### Test 2: EBS volume becomes unavailable

I detached the data volume, created a new volume from the snapshot in the same AZ, attached it and mounted it (without formatting). The test file was back.

![EBS restored](../screenshots/33-ebs-restored.png)

### Test 3: RDS database deleted by mistake (step 13)

1. Took a manual snapshot, then deleted the database (with a final snapshot). The app showed a database connection error.
2. Restored the snapshot as `sms-db-restored` in the same DB subnet group with `sms-rds-sg`.
3. The restored database gets a new endpoint, so I changed `DB_HOST` in `.env` and restarted the service. The records were back.

Recovery time: **___ minutes** (fill in)

![RDS deleted](../screenshots/34-rds-deleted.png)
![RDS restore](../screenshots/35-rds-restore.png)
![RDS restored app](../screenshots/36-rds-restored-app.png)

### Test 4: Backup job fails

I forced a failed job and checked the error message in AWS Backup jobs. The EventBridge rule sent the alert email.

![Failed job](../screenshots/37-backup-failure.png)

### Test 5: EFS mount unavailable

I removed the NFS 2049 rule from `sms-efs-sg`. The mount command timed out. After adding the rule back, the mount worked.

![EFS failure](../screenshots/38-efs-mount-failure.png)

---

## 7. Problems I faced and how I fixed them

| Problem | Cause | Fix |
|---|---|---|
| SSH connection timed out | Security group had an old or IPv6 address for "My IP" | Used my IPv4 address with /32 |
| Browser said 127.0.0.1 refused to connect | Used the address Flask prints in the terminal | Opened `http://<EC2 public IP>:5000` |
| App error: unknown MySQL server host `<rds-endpoint>` | Placeholder left in `.env` | Put the real RDS endpoint |
| MySQL error 1045 access denied | Wrong master password in `.env` | Reset the RDS master password and updated `.env` |
| systemd status 203/EXEC | Service file used `/home/ec2-user`, but the project was in `/root` | Corrected `User`, `WorkingDirectory` and `ExecStart` paths |
| EFS mount timed out | Mount targets were using the default security group | Changed them to `sms-efs-sg` |
| CloudWatch metric `NumberOfBackupJobsFailed` not found | The metric only appears after a job has failed | Used an EventBridge rule for failures |
| No notification option in vault page | Newer console removed it | Used EventBridge to SNS |

## 8. What I learned

- Backups are only useful if I have tested the restore.
- A restored RDS database has a new endpoint, so the application settings must be updated.
- An AMI with the app set up as a service makes recovery quick.
- Security groups should refer to other security groups (for EFS and RDS) instead of IP addresses.
- Cross-Region copies are needed for a real disaster plan, but they cost money, so I deleted them after testing.
- EventBridge and SNS are a simple way to get alerts for backup jobs.

## 9. Cost control and cleanup

I used small instance types and volumes and kept only a few recovery points. After the tests I deleted the EC2 instances, volumes, RDS databases and snapshots, EFS, AMIs, backup recovery points (in Mumbai and Singapore), the vaults, alarms, the lifecycle policy, the S3 bucket and finally the VPC.

## 10. Job roles this project relates to

AWS Cloud Engineer, Cloud Operations Engineer, Backup Administrator, Infrastructure Engineer.
