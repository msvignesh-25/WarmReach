
import { CognitoAuth } from "amazon-cognito-identity-js";

const USER_POOL_ID = "ap-south-1_11aQpK4we";
const CLIENT_ID = "7ijfh60a8421r14riefsv2jb01";
const BASE_URL = "https://1p0jmopdw3.execute-api.ap-south-1.amazonaws.com/api";
const REQUEST_ID = "387bf494-08c3-4223-840b-83d8bae14cb4";

async function main() {
  const password = process.env.WR_COORDINATOR_PASSWORD;
  if (!password) throw new Error("Coordinator password environment variable is missing.");

  const auth = new CognitoAuth({ userPoolId: USER_POOL_ID, clientId: CLIENT_ID });
  const result = await auth.signIn({
    username: "warmreach-coordinator-demo",
    password,
  });

  if (!result.isSignedIn) throw new Error("Coordinator sign-in did not complete.");

  const session = await auth.fetchAuthSession();
  const token = session.tokens?.accessToken?.toString();
  if (!token) throw new Error("No Cognito access token returned.");

  const response = await fetch(
    `${BASE_URL}/assistance-requests/${REQUEST_ID}/status`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        status: "REVIEWED",
        expected_version: 1,
      }),
    }
  );

  const data = await response.json();
  console.log("HTTP status:", response.status);

  if (response.status !== 200) {
    throw new Error(JSON.stringify(data));
  }

  if (data.status !== "REVIEWED" || data.version !== 2) {
    throw new Error("Unexpected updated request state.");
  }

  console.log("PASS: Coordinator updated request status.");
  console.log("New status:", data.status);
  console.log("New version:", data.version);
  console.log("Request ID:", data.request_id);
}

main().catch((error) => {
  console.error("STATUS TEST FAILED:", error.message);
  process.exitCode = 1;
});
