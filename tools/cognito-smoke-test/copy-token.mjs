
import { CognitoAuth } from "amazon-cognito-identity-js";
import { spawnSync } from "node:child_process";

const auth = new CognitoAuth({
  userPoolId: "ap-south-1_11aQpK4we",
  clientId: "7ijfh60a8421r14riefsv2jb01",
});

const password = process.env.WR_VOLUNTEER_PASSWORD;

if (!password) {
  throw new Error("Volunteer password environment variable is missing.");
}

const result = await auth.signIn({
  username: "warmreach-volunteer-demo",
  password,
});

if (!result.isSignedIn) {
  throw new Error("Cognito sign-in did not complete.");
}

const session = await auth.fetchAuthSession();
const token = session.tokens?.accessToken?.toString();

if (!token) {
  throw new Error("No access token returned.");
}

const copied = spawnSync("clip", [], {
  input: token,
  encoding: "utf8",
});

if (copied.status !== 0) {
  throw new Error("Could not copy token to clipboard.");
}

console.log("Volunteer authenticated successfully.");
console.log("Access token copied to clipboard. It was not printed.");
