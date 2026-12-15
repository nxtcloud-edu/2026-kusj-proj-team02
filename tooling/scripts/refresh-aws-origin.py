"""Refresh the demo gateway after a lab stop/start changes the EC2 public IP."""
import ipaddress

import boto3

REGION = "us-east-1"
API_ID = "6yha8ab4w0"
INSTANCE_ID = "i-0702b8e069e04a0af"
PREFIX = "kusj-proj-team02-"


def main():
    ec2 = boto3.client("ec2", region_name=REGION)
    gateway = boto3.client("apigatewayv2", region_name=REGION)
    response = ec2.describe_instances(InstanceIds=[INSTANCE_ID])
    instance = response["Reservations"][0]["Instances"][0]
    tags = {t["Key"]: t["Value"] for t in instance["Tags"]}
    if tags.get("Name") != PREFIX + "ec2" or instance["State"]["Name"] != "running":
        raise SystemExit("Check the running course instance first")
    ip = ipaddress.IPv4Address(instance["PublicIpAddress"])
    if not ip.is_global or gateway.get_api(ApiId=API_ID)["Name"] != PREFIX + "apigateway":
        raise SystemExit("Check gateway and IP")
    integration, = gateway.get_integrations(ApiId=API_ID)["Items"]
    if (integration["IntegrationType"] != "HTTP_PROXY" or
            not integration.get("RequestParameters", {}).get("overwrite:header.x-dondream-origin")):
        raise SystemExit("Check gateway mapping")
    uri = f"http://{ip}:8000"
    if integration["IntegrationUri"] != uri:
        gateway.update_integration(ApiId=API_ID, IntegrationId=integration["IntegrationId"],
                                   IntegrationUri=uri)
        print("Updated gateway origin")
    else:
        print("Gateway origin is current")


if __name__ == "__main__":
    main()
