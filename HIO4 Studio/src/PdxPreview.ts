import * as THREE from 'three';
import {TGALoader} from 'three/addons/loaders/TGALoader.js';

export async function loadPdxPreview(modelUid:string,signal:AbortSignal):Promise<{object:THREE.Group;warnings:string[]}> {
 const response=await fetch('/api/model-preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({model_uid:modelUid}),signal});
 const data=await response.json();
 if(!response.ok||!data.ok)throw Error(data.error||'模型预览解析失败');
 const result=data.result;const object=new THREE.Group();const textures=new Map<string,THREE.Texture>();
 try {
  for(const [key,value] of Object.entries(result.textures) as [string,{url:string;extension:string}][]){
   if(signal.aborted)throw new DOMException('Aborted','AbortError');
   try {
    const texture=await (value.extension==='.tga'?new TGALoader():new THREE.TextureLoader()).loadAsync(value.url);
    texture.colorSpace=THREE.SRGBColorSpace;texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
    textures.set(key,texture);
   }catch{result.warnings.push('贴图无法显示：'+key);}
  }
  if(signal.aborted)throw new DOMException('Aborted','AbortError');
  for(const part of result.parts){
   const geometry=new THREE.BufferGeometry();
   geometry.setAttribute('position',new THREE.Float32BufferAttribute(part.positions,3));
   geometry.setIndex(part.indices);
   if(part.normals.length)geometry.setAttribute('normal',new THREE.Float32BufferAttribute(part.normals,3));else geometry.computeVertexNormals();
   if(part.uv.length)geometry.setAttribute('uv',new THREE.Float32BufferAttribute(part.uv,2));
   const material=new THREE.MeshStandardMaterial({map:textures.get(part.texture)||null,color:0xffffff,roughness:.85,metalness:0,side:THREE.DoubleSide});
   const mesh=new THREE.Mesh(geometry,material);mesh.name=part.name;object.add(mesh);
  }
  object.scale.setScalar(result.scale);return {object,warnings:result.warnings};
 }catch(error){object.traverse(o=>{const m=o as THREE.Mesh;m.geometry?.dispose();if(m.material&&!Array.isArray(m.material))m.material.dispose();});textures.forEach(t=>t.dispose());throw error;}
}
