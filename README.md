## AWS Project: Backup, Disaster Recovery and Business Continuity

I deployed this Student Management System on AWS (EC2, RDS MySQL, EBS, EFS, S3 in a custom VPC) and built a backup and disaster recovery setup around it using AWS Backup, EBS snapshots, AMIs, a cross-Region copy to Singapore, and CloudWatch, EventBridge and SNS alerts. I also tested recovery after an EC2 failure, a lost EBS volume and a deleted RDS database.

![Architecture](docs/architecture.png)

Full documentation with screenshots: [docs/AWS_Backup_DR_Documentation.md](docs/AWS_Backup_DR_Documentation.md)

Services used: EC2, EBS, EFS, S3, RDS, AWS Backup, Data Lifecycle Manager, VPC, IAM, KMS, CloudWatch, CloudTrail, EventBridge, SNS.
