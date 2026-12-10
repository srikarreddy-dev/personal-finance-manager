const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
export type Transaction = {id:string;amount:string;kind:"income"|"expense";category:string;description:string|null;occurred_at:string};
export type Summary = {year:number;month:number;income:string;expenses:string;net_cash_flow:string;expense_by_category:{category:string;amount:string}[]};
export type MonthlyReport = Summary & {currency:string;budget_total:string;unbudgeted_expenses:string;budget_breakdown:{category:string;limit:string;spent:string;remaining:string}[]};
export type Goal = {id:string;name:string;target_amount:string;saved_amount:string;target_date:string|null;status:string;created_at?:string};
export type GoalEntry = {id:string;goal_id:string;amount:string;entry_type:"contribution"|"withdrawal";note:string|null;occurred_at:string;created_at?:string};
export type Budget = {id:string;category:string;monthly_limit:string;year:number;month:number};
// Bearer tokens live only in memory; refreshing requires sign-in.
let token = "";
try { localStorage.removeItem("ztf_token"); } catch { /* storage unavailable */ }
export function setToken(value:string){token=value;}
export class ApiError extends Error {
 constructor(message:string, public readonly status:number){super(message);this.name="ApiError";}
}
export function getToken(){return token;}
export async function request<T>(path:string, options:RequestInit={}):Promise<T>{
 const headers = new Headers(options.headers);
 if(token)headers.set("Authorization", "Bearer "+token);
 if(options.body && !(options.body instanceof FormData) && !(options.body instanceof URLSearchParams) && !headers.has("Content-Type"))headers.set("Content-Type","application/json");
 if(!API)throw new Error("The application API is not configured. Please contact support.");
 let response:Response;
 try { response=await fetch(API+path,{...options,headers,cache:"no-store"}); }
 catch(error){if(error instanceof DOMException && error.name==="AbortError")throw error;throw new Error("Cannot reach the server. Please retry.");}
 if(response.status===204)return undefined as T;
 let body:any;
 try{body=await response.json();}
 catch{throw new ApiError(response.status>=500?"The server is temporarily unavailable. Please retry.":"Unexpected server response. Please refresh and retry.",response.status);}
 if(!response.ok)throw new ApiError(typeof body.detail==="string"?body.detail:"Request failed. Check the entered values.",response.status);
 return body as T;
}
export async function signIn(email:string,password:string){const form=new URLSearchParams({username:email,password});const result=await request<{access_token:string}>("/auth/token",{method:"POST",body:form,headers:{"Content-Type":"application/x-www-form-urlencoded"}});if(typeof result.access_token!=="string"||!result.access_token)throw new Error("Invalid sign-in response.");setToken(result.access_token);}
export async function signUp(email:string,password:string){await request("/auth/register",{method:"POST",body:JSON.stringify({email,password})});await signIn(email,password);}

export async function downloadCSV(year:number, month:number, signal?:AbortSignal):Promise<string>{
 const current=getToken();
 if(!API || !current)throw new Error("Sign in before exporting data.");
 const response=await fetch(API+"/account/transactions.csv?year="+year+"&month="+month,{
   headers:{Authorization:"Bearer "+current},cache:"no-store",signal
 });
 if(!response.ok){
   const body=await response.json().catch(()=>({}));
   throw new ApiError(typeof body.detail==="string"?body.detail:"Could not export transactions.",response.status);
 }
 if(getToken()!==current)throw new Error("Session ended.");
 if(!response.headers.get("Content-Type")?.includes("text/csv"))throw new Error("Unexpected export response.");
 return response.text();
}
