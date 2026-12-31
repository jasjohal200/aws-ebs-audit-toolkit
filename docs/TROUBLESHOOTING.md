# Troubleshooting

Common problems with the EBS audit toolkit, and what to check first.
Adapted for the Jas Johal portfolio version.

## The report finds 0 volumes

Work through the filters in order:

1. **State:** only volumes in the `available` state are reported. Attached
   (`in-use`) volumes are excluded on purpose.
2. **Age:** a volume must be created before the cutoff. With the default
   `--older-than-days 30`, anything created in the last 30 days is excluded.
   Try `--older-than-days 1` against the fixture to confirm the tool works.
3. **Region:** live mode checks one region per run (`--region`). Volumes in
   other regions will not appear.
4. **Accounts:** live mode only checks active Organizations accounts where
   the audit role can be assumed.

Against the bundled fixture you should always see 2 volumes and $12.00. If
you do not, the problem is local, not AWS.

## `ERROR:` with a file or JSON message in fixture mode

The fixture must be JSON with an `accounts` list; each account needs
`account_id`, `region` and `volumes`, and each volume needs `VolumeId`,
`State`, `Size` and `CreateTime`. Compare your file with
`fixtures/volumes.json`. A trailing comma or a missing field is the usual
cause. The tool exits with code 2 and writes no report in this case.

## Live mode fails with a credentials or permission error

- `NoCredentialsError` or similar: configure credentials first
  (`aws configure`, environment variables, or an instance/task role), then
  confirm with `aws sts get-caller-identity`.
- Access denied listing accounts: the starting identity needs permission to
  list Organizations accounts, which normally means running from the
  management account or a delegated administrator.
- Access denied assuming `EbsAuditRole`: the role must exist in each member
  account, trust the starting identity, and allow EC2 describe calls.
  Test one account manually with
  `aws sts assume-role --role-arn arn:aws:iam::<account-id>:role/EbsAuditRole --role-session-name test`.
- `ModuleNotFoundError: boto3`: install it with `pip install boto3`.
  Fixture mode does not need it.

## The cost estimate does not match the AWS bill

Expected. The estimate is size times one flat rate (`--rate`, default
$0.08 per GiB-month). Real EBS pricing depends on volume type (gp2, gp3,
io1/io2, st1, sc1), region, and provisioned IOPS/throughput. Use the report
to rank cleanup candidates, then confirm current pricing before quoting
savings to anyone.

## A volume I know was detached recently is in the report

Age is measured from volume **creation** time, not detach time, because EC2
does not record when a volume was detached. An old volume detached
yesterday appears straight away. That is why the deletion plan is a review
list: confirm with the owner, check for snapshots or tags, and follow your
change process before deleting anything.

## CSV file looks wrong in a spreadsheet

The CSV is standard comma-separated text with a header row, sorted by
estimated monthly cost descending. If amounts show as text, import the file
instead of double-clicking it, and set the cost and size columns to numbers.
Account IDs are written as text so leading zeros are preserved.

## Still stuck

Re-run in fixture mode first. If the fixture passes, the logic is fine and
the issue is credentials, permissions, region or account scope. Capture the
exact command, the full error, the region, and
`aws sts get-caller-identity` output (account and role only, never secret
keys) before escalating.
