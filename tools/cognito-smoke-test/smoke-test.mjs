
import { CognitoAuth } from "amazon-cognito-identity-js";

const USER_POOL_ID = "ap-south-1_11aQpK4we";
const CLIENT_ID = "7ijfh60a8421r14riefsv2jb01";
const BASE_URL = "https://1p0jmopdw3.execute-api.ap-south-1.amazonaws.com/api";

async function authenticate(username, password) {
  const auth = new CognitoAuth({
    userPoolId: USER_POOL_ID,
    clientId: CLIENT_ID,
  });

  const result = await auth.signIn({ username, password });

  if (!result.isSignedIn) {
    throw new Error(
      `Sign-in did not complete for ${username}. Next step: ${result.nextStep?.signInStep ?? "unknown"}`
    );
  }

  const session = await auth.fetchAuthSession();
  const token = session.tokens?.accessToken?.toString();

  if (!token) {
    throw new Error(`No access token returned for ${username}.`);
  }

  console.log(`Authenticated: ${username}`);
  return token;
}

async function apiRequest(path, token, method = "GET", body) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });

  const text = await response.text();
  let data;

  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }

  return { status: response.status, data };
}

function assertStatus(label, actual, expected) {
  if (actual !== expected) {
    throw new Error(`${label}: expected HTTP ${expected}, received HTTP ${actual}.`);
  }
  console.log(`PASS: ${label} (HTTP ${actual})`);
}

async function main() {
  const volunteerPassword = process.env.WR_VOLUNTEER_PASSWORD;
  const coordinatorPassword = process.env.WR_COORDINATOR_PASSWORD;

  if (!volunteerPassword || !coordinatorPassword) {
    throw new Error("Set both password environment variables before running.");
  }

  // 1. Authenticate both test users.
  const volunteerToken = await authenticate(
    "warmreach-volunteer-demo",
    volunteerPassword
  );

  const coordinatorToken = await authenticate(
    "warmreach-coordinator-demo",
    coordinatorPassword
  );

  // 2. Volunteer creates one synthetic assistance request.
  const createResult = await apiRequest(
    "/assistance-requests",
    volunteerToken,
    "POST",
    {
      description: "WarmReach deployment verification test request.",
      need_category: "blanket",
      items_requested: ["blanket"],
      location_text: "Demo Test Location",
      language: "en",
    }
  );

  assertStatus("Volunteer creates assistance request", createResult.status, 201);

  const requestId = createResult.data?.request_id;
  if (!requestId) {
    throw new Error("Create response did not contain request_id.");
  }
  console.log(`Created test request: ${requestId}`);

  // 3. Volunteer must not access coordinator-only listing.
  const volunteerList = await apiRequest(
    "/assistance-requests",
    volunteerToken
  );
  assertStatus("Volunteer denied coordinator listing", volunteerList.status, 403);

  // 4. Coordinator must be able to list requests.
  const coordinatorList = await apiRequest(
    "/assistance-requests",
    coordinatorToken
  );
  assertStatus("Coordinator can list requests", coordinatorList.status, 200);

  const found = coordinatorList.data?.items?.some(
    (item) => item.request_id === requestId
  );

  if (!found) {
    throw new Error(
      "Coordinator list did not contain the newly created request."
    );
  }
  console.log("PASS: Coordinator can read the created request from persistent storage.");

  // 5. Coordinator retrieves the specific request.
  const coordinatorGet = await apiRequest(
    `/assistance-requests/${requestId}`,
    coordinatorToken
  );
  assertStatus("Coordinator can retrieve specific request", coordinatorGet.status, 200);

  console.log("\nAll WarmReach Cognito/API/DynamoDB smoke tests passed.");
}

main().catch((error) => {
  console.error("\nSMOKE TEST FAILED:", error.message);
  process.exitCode = 1;
});
