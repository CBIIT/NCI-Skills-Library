import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CICD = ROOT / "framework" / "cicd"
LANGUAGE_GUIDES = ["cloud-one-python-deploy.md", "cloud-one-nodejs-deploy.md", "cloud-one-java-deploy.md"]


def yaml_blocks(text):
    return re.findall(r"```yaml\n(.*?)```", text, re.S)


class CloudOneSharedGatewayTest(unittest.TestCase):
    def test_gateway_template_exports_what_app_templates_import(self):
        gateway = (CICD / "cloud-one-team-gateway.yaml").read_text(encoding="utf-8")
        for name in ("RestApiId", "RootResourceId", "StageName"):
            self.assertIn(f"Name: !Sub '${{AWS::StackName}}-{name}'", gateway)
        self.assertIn("Types: [REGIONAL]", gateway)

    def test_foundation_defines_shared_gateway_rules(self):
        foundation = (CICD / "cloud-one-deploy.md").read_text(encoding="utf-8")
        self.assertIn("## Shared team API Gateway", foundation)
        self.assertIn("**Never update the gateway stack in place.**", foundation)
        self.assertIn("**Do not use a Lambda Function URL**", foundation)
        self.assertIn("same owning team and the same data sensitivity", foundation)
        self.assertIn("Never detach, weaken, or modify the managed WAF", foundation)
        self.assertIn("redeploys its existing shared stage", foundation)
        self.assertIn("`healthCheckUrl` set to `<AppUrl>health`", foundation)

    def test_language_guides_deploy_onto_the_shared_gateway(self):
        for guide in LANGUAGE_GUIDES:
            with self.subTest(guide=guide):
                text = (CICD / guide).read_text(encoding="utf-8")
                blocks = yaml_blocks(text)
                template = next(block for block in blocks if "Transform: AWS::Serverless-2016-10-31" in block)
                workflow = next(block for block in blocks if block.startswith("name: deploy"))

                self.assertIn("cloud-one-deploy.md#shared-team-api-gateway", text)
                self.assertNotIn("FunctionUrlConfig", template)
                self.assertNotIn("Type: AWS::Serverless::Api", template)
                self.assertIn("PermissionBoundary_PowerUser", template)
                self.assertIn("'Fn::ImportValue': !Sub '${GatewayStackName}-RestApiId'", template)
                self.assertIn("${ApiId}/*/*/${AppSlug}/*", template)

                self.assertIn("--template-file infra/team-gateway.yaml", workflow)
                self.assertIn("aws apigateway create-deployment", workflow)
                self.assertIn("CREATE_COMPLETE|UPDATE_COMPLETE|UPDATE_ROLLBACK_COMPLETE)", workflow)
                self.assertIn("steps.gateway.outputs.ready == 'true'", workflow)
                self.assertIn("CAPABILITY_NAMED_IAM", workflow)


if __name__ == "__main__":
    unittest.main()
