import {createContext,useContext,useEffect,useState,type ReactNode} from 'react'
import {Navigate,useLocation} from 'react-router-dom'
import {API_BASE,MOCK} from './api'
type Profile={name:string;picture:string;sub:string}
const C=createContext<{profile:Profile|null;ready:boolean;login:(credential:string)=>Promise<void>;localLogin:(email:string,password:string,name?:string)=>Promise<void>;logout:()=>Promise<void>}>(null!)
export const useAuth=()=>useContext(C)
export function AuthProvider({children}:{children:ReactNode}){
 const [profile,setProfile]=useState<Profile|null>(null),[ready,setReady]=useState(false)
 useEffect(()=>{fetch(`${API_BASE}/api/v1/auth/me`,{credentials:'include'}).then(r=>r.ok?r.json():null).then(setProfile).catch(()=>setProfile(null)).finally(()=>setReady(true))},[])
 async function login(credential:string){const r=await fetch(`${API_BASE}/api/v1/auth/google`,{method:'POST',credentials:'include',headers:{'Content-Type':'application/json'},body:JSON.stringify({credential})});if(!r.ok)throw Error('Google login failed');setProfile(await r.json())}
 async function localLogin(email:string,password:string,name?:string){const r=await fetch(`${API_BASE}/api/v1/auth/${name===undefined?"login":"signup"}`,{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,password,name:name??""})});if(!r.ok)throw Error("Unable to authenticate. Check your details.");setProfile(await r.json())}
 async function logout(){const r=await fetch(`${API_BASE}/api/v1/auth/logout`,{method:'POST',credentials:'include'});if(!r.ok)throw Error('Logout failed');setProfile(null)}
 return <C.Provider value={{profile,ready,login,localLogin,logout}}>{children}</C.Provider>
}
export function RequireAuth({children}:{children:ReactNode}){const {profile,ready}=useAuth();const location=useLocation();if(MOCK)return <>{children}</>;if(!ready)return <p>Checking session...</p>;return profile?<>{children}</>:<Navigate to="/login" state={{from:location.pathname}} replace/>}
