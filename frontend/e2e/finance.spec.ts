import { test, expect, type Page } from "@playwright/test";

// Deny every request except the disposable runner's UI and API.
test.beforeEach(async({context})=>{
  await context.route("**/*",route=>{
    const url=new URL(route.request().url());
    return ["http://127.0.0.1:5173","http://127.0.0.1:10000"].includes(url.origin)
      ? route.continue() : route.abort();
  });
});
const password = "Synthetic-ci-only-password-123!";
const email = (name: string) => name + "-" + Date.now() + "@example.com";
const amount = (page: Page, label: string) => page.getByLabel(label, {exact:true});
async function register(page:Page, address:string) {
  await page.goto("/");
  await page.getByRole("button",{name:"Create account",exact:true}).click();
  await page.getByLabel("Email address").fill(address);
  await page.getByLabel("Password",{exact:true}).fill(password);
  await page.getByRole("button",{name:"Create your account"}).click();
  await expect(page.locator(".stats")).toBeVisible();
  await page.getByLabel("Reporting month").fill("2026-12");
  await expect(page.locator(".stats")).toBeVisible();
}
async function transaction(page:Page, kind:"Income"|"Expense", category:string, value:string) {
  await page.getByRole("button",{name:"Add transaction",exact:true}).click();
  await page.getByRole("button",{name:kind,exact:true}).click();
  await amount(page,"Amount (₹)").fill(value);
  await page.getByLabel("Category",{exact:true}).fill(category);
  await page.getByLabel("Date",{exact:true}).fill("2026-12-15");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.locator(".stats")).toBeVisible();
}
async function ledger(page:Page, action:string, value:string) {
  await page.getByRole("button",{name:action,exact:true}).click();
  await amount(page,"Amount (₹)").fill(value);
  await page.getByLabel("Date",{exact:true}).fill("2026-12-15");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".modal")).toHaveCount(0);
  await expect(page.locator(".goal-card")).toBeVisible();
}

test("synthetic financial journey and browser account isolation",async({page})=>{
  const owner=email("browser-owner");
  await register(page,owner);
  await transaction(page,"Income","Salary","50000");
  await transaction(page,"Expense","Food","5000");
  await expect(page.locator(".stat").filter({hasText:"Total income"})).toContainText("₹50,000.00");
  await expect(page.locator(".stat").filter({hasText:"Total expenses"})).toContainText("₹5,000.00");
  await expect(page.locator(".stat").filter({hasText:"Net cash flow"})).toContainText("₹45,000.00");

  await page.getByRole("button",{name:"Budgets",exact:true}).click();
  await page.getByRole("button",{name:"Create budget"}).click();
  await page.getByLabel("Category",{exact:true}).fill("Food");
  await amount(page,"Monthly limit (₹)").fill("8000");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".budget-card")).toContainText("₹3,000.00 remaining");
  await page.getByRole("button",{name:"Edit Food budget",exact:true}).click();
  await amount(page,"Monthly limit (₹)").fill("4000");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".budget-card")).toContainText("₹1,000.00 over budget");

  await page.getByRole("button",{name:"Savings goals",exact:true}).click();
  await page.getByRole("button",{name:"Create goal",exact:true}).click();
  await page.getByLabel("Goal name").fill("Emergency Fund");
  await amount(page,"Target amount (₹)").fill("100000");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".goal-card")).toContainText("Emergency Fund");
  await ledger(page,"Add contribution to Emergency Fund","10000");
  await expect(page.locator(".goal-card")).toContainText("₹10,000.00 saved");
  await ledger(page,"Record withdrawal from Emergency Fund","2500");
  await expect(page.locator(".goal-card")).toContainText("₹7,500.00 saved");
  await page.getByRole("button",{name:"View ledger for Emergency Fund"}).click();
  await expect(page.locator(".ledger-row")).toHaveCount(2);
  await page.getByRole("button",{name:"Export my data",exact:true}).click({ trial:true });
  await page.getByRole("button",{name:"Record withdrawal from Emergency Fund",exact:true}).click();
  await amount(page,"Amount (₹)").fill("7500.01");
  await page.getByLabel("Date",{exact:true}).fill("2026-12-15");
  await page.getByRole("button",{name:"Save changes"}).click();
  await expect(page.locator(".modal .error")).toContainText("Withdrawal exceeds");
  await page.getByRole("button",{name:"Close dialog"}).click();
  await expect(page.locator(".goal-card")).toContainText("₹7,500.00 saved");

  // Verify the export through the UI and confirm the browser downloads a JSON file.
  page.once("dialog", dialog=>dialog.accept());
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button",{name:"Export my data",exact:true}).click();
  const download = await downloaded;
  expect(download.suggestedFilename()).toMatch(/^zero-to-freedom-export-.*\.json$/);
  await download.delete();
  // Verify the keyboard can enter and dismiss a financial form.
  await page.getByRole("button",{name:"Create goal",exact:true}).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByLabel("Goal name")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.setViewportSize({width:390,height:844});
  await page.getByRole("button",{name:"Sign out",exact:true}).click();
  await expect(page.getByRole("button",{name:"Sign in securely"})).toBeVisible();
  await expect(page.locator(".goal-card")).toHaveCount(0);
  expect(await page.evaluate(()=>localStorage.getItem("ztf_token"))).toBeNull();
  await page.setViewportSize({width:1280,height:800});

  await register(page,email("browser-isolation"));
  await expect(page.locator(".stat").filter({hasText:"Total income"})).toContainText("₹0.00");
  await expect(page.locator(".stat").filter({hasText:"Total expenses"})).toContainText("₹0.00");
  await page.getByRole("button",{name:"Savings goals",exact:true}).click();
  await expect(page.locator(".goal-card")).toHaveCount(0);
  await expect(page.getByText("No savings goals yet.",{exact:false})).toBeVisible();
  await page.reload();
  await expect(page.getByRole("button",{name:"Sign in securely"})).toBeVisible();
  await page.getByLabel("Email address").fill(owner);
  await page.getByLabel("Password",{exact:true}).fill(password);
  await page.getByRole("button",{name:"Sign in securely"}).click();
  await expect(page.locator(".stats")).toBeVisible();
  await page.getByLabel("Reporting month").fill("2026-12");
  await expect(page.locator(".stat").filter({hasText:"Net cash flow"})).toContainText("₹45,000.00");
  await page.getByRole("button",{name:"Reports",exact:true}).click();
  await expect(page.locator(".report-grid")).toContainText("₹45,000.00");
  page.once("dialog", dialog=>dialog.accept());
  const csvDownload=page.waitForEvent("download");
  await page.getByRole("button",{name:"Export transactions CSV",exact:true}).click();
  const csvFile=await csvDownload;
  expect(csvFile.suggestedFilename()).toBe("transactions-2026-12.csv");
  await csvFile.delete();
  await page.getByRole("button",{name:"Change password",exact:true}).click();
  const nextPassword="Synthetic-updated-password-123!";
  await page.getByLabel("Current password",{exact:true}).fill(password);
  await page.getByLabel("New password",{exact:true}).fill(nextPassword);
  await page.getByLabel("Confirm new password",{exact:true}).fill(nextPassword);
  await page.getByRole("button",{name:"Save changes",exact:true}).click();
  await expect(page.getByRole("button",{name:"Sign in securely"})).toBeVisible();
  await page.getByLabel("Email address").fill(owner);
  await page.getByLabel("Password",{exact:true}).fill(nextPassword);
  await page.getByRole("button",{name:"Sign in securely"}).click();
  await expect(page.locator(".stats")).toBeVisible();
});
