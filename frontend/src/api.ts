const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
export type Transaction = {id:string;amount:string;kind:"income"|"expense";category:string;description:string|null;occurred_at:string};
export type Summary = {year:number;month:number;income:string;expenses:string;net_cash_flow:string;expense_by_category:{category:string;amount:string}[]};
export type Goal = {id:string;name:string;target_amount:string;saved_amount:string;target_date:string|null;status:string;created_at?:string};
export type GoalEntry = {id:string;goal_id:string;amount:string;entry_type:"contribution"|"withdrawal";note:string|null;occurred_at:string;created_at?:string};
export type Budget = {id:string;category:string;monthly_limit:string;year:number;month:number};
let token = localStorage.getItem("ztf_token") || "";
export function setToken(value:string){token=value;if(value)localStorage.setItem("ztf_token",value);else localStorage.removeItem("ztf_token");}
export function getToken(){return token;}
export async function request<T>(path:string, options:RequestInit={}):Promise<T>{
 const headers = new Headers(options.headers);
 if(token)headers.set("Authorization", "Bearer "+token);
 if(options.body && !(options.body instanceof FormData) && !(options.body instanceof URLSearchParams) && !headers.has("Content-Type"))headers.set("Content-Type","application/json");
 const response=await fetch(API+path,{...options,headers});
 if(response.status===204)return undefined as T;
 const body=await response.json().catch(()=>({detail:"Unexpected server response"}));
 if(!response.ok)throw new Error(body.detail || "Request failed");
 return body as T;
}
export async function signIn(email:string,password:string){const form=new URLSearchParams({username:email,password});const result=await request<{access_token:string}>("/auth/token",{method:"POST",body:form,headers:{"Content-Type":"application/x-www-form-urlencoded"}});setToken(result.access_token);}
export async function signUp(email:string,password:string){await request("/auth/register",{method:"POST",body:JSON.stringify({email,password})});await signIn(email,password);}
