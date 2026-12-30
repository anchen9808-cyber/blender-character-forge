const rigStudio=[]
function gradeSurface(m,geo,faded){
 const fibers=/^04\s+.*(发束|单丝|胎发)/.test(m.name)
 const face=/面部/.test(m.name)
 const otherSkin=/耳廓|颈部|雀斑|手指|指节|掌心|手臂|手背/.test(m.name)
 const pearl=/眼白|眼缘|虹膜|瞳孔|睫毛/.test(m.name)
 const textile=/绒|针织|帆布|棉|纱线|呢|羊毛|罗纹|灯芯|丹宁|针目|毛羽/.test(m.name)
 const velour=/内垫|纤维|羊羔绒|绒线|羊圈绒|细针织|绞花|拉毛/.test(m.name)
 const kind=new T.Vector4(fibers?(/发束/.test(m.name)?1:.82):0,face?1:otherSkin?.64:0,+pearl,velour?1.78:+textile)
 const uv=new T.Vector4(m.map?.repeat?.x||1,m.map?.repeat?.y||1,m.map?.offset?.x||0,m.map?.offset?.y||0)
 geo.setAttribute('studioLighting',geo.attributes.uv2)
 geo.setAttribute('studioBand',geo.attributes.uv1)
 m.onBeforeCompile=(sh,rend)=>{
   sh.uniforms.studioUV={value:uv}
   sh.uniforms.surfaceClass={value:kind}
   sh.uniforms.paleMode={value:faded?1:0}
   sh.vertexShader='uniform vec4 studioUV;attribute vec2 studioLighting; attribute vec2 studioBand; varying vec2 shadeField; varying vec3 combDirection; varying float glaze;\n'+
    sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n shadeField=clamp(studioLighting*studioUV.xy+studioUV.zw,0.,1.); glaze=studioBand.y; combDirection=normalMatrix*(vec3(uv,studioBand.y)*2.-1.);')
   sh.fragmentShader='uniform vec4 surfaceClass;uniform float paleMode;varying vec2 shadeField;varying vec3 combDirection;varying float glaze;\n'+sh.fragmentShader
      .replace('#include <color_fragment>',`
        #include <color_fragment>
        float strand=surfaceClass.x, skin=surfaceClass.y, eye=surfaceClass.z, fabric=surfaceClass.w;
        float softEnergy=shadeField.x*1.59375;
        float sky=smoothstep(.01,.967,shadeField.y);
        float keyFlux=max(.021,softEnergy*softEnergy);
        float clipLight=min(keyFlux,1.);
        diffuseColor.rgb/= .664+.206*min(softEnergy,1.10)+.130*shadeField.y;
        if(paleMode>.2){
          float part=.505+.185*skin-.024*strand+.24*eye;
          vec3 milk=pow(max(vec3(.0007),diffuseColor.rgb),vec3(part))*pow(vec3(.737,.697,.654),vec3(1.-part));
          diffuseColor.rgb=mix(vec3(dot(milk,vec3(.2126,.7152,.0722))),milk,.747);
        }
      `).replace('#include <aomap_fragment>',`
        #include <aomap_fragment>
        vec3 standard=reflectedLight.directDiffuse+reflectedLight.indirectDiffuse;
        vec3 windowDir = normalize(mat3(viewMatrix)*vec3(.718,.641,.54));
        vec3 lookDir = normalize(vViewPosition);
        vec3 halfway = normalize(windowDir+lookDir);
        float toward=max(0.,dot(normal,windowDir));
        float edge=1.-clamp(dot(lookDir,normal),0.,1.);
        float strobe=clamp(dot(halfway,normal),0.,1.);
        vec3 warmWrap=mix(vec3(1.),vec3(1.035,.979,.947)*(.731+.396*toward),skin);
        float plush=max(0.,fabric-1.);
        float contact=mix(.572+.154*skin+.022*strand+.105*eye-.208*plush-.023*fabric,1.028,sky);
        contact*=mix(1.,.86+.159*sky,plush);
        contact*=1.+(.072*strand+.064*fabric)*(sky-.45);
        float fill=.263+.049*strand+.057*skin+.011*fabric-.026*plush;
        float area=(.705+.127*strand-.009*fabric)*pow(keyFlux,1.045)+.046+.065*strand;
        reflectedLight.indirectDiffuse=standard*warmWrap*fill*mix(1.,.441+.578*clipLight,skin)*contact;
        reflectedLight.directDiffuse=material.diffuseColor*warmWrap*area*contact;
        float gloss=(.176+.352*min(1.30,keyFlux))*(1.-.38*strand+.09*skin-.18*fabric);
        reflectedLight.directSpecular*=gloss*mix(.66,1.,sky);
        reflectedLight.indirectSpecular*=.65*mix(.51,1.,sky);
        float anti=1.-.41*paleMode;
        float satiny=pow(strobe,21.)*.0105 +edge*edge*.0119;
        reflectedLight.indirectSpecular+=vec3(1.,.932,.908)*satiny*strand*smoothstep(.086,.72,keyFlux)*anti;
        if(strand>.93){
          vec3 flow=normalize(combDirection+vec3(0.000003));
          vec3 keyDir=normalize(mat3(viewMatrix)*vec3(-.526,.962,.83));
          vec3 bounceDir=normalize(mat3(viewMatrix)*vec3(.52,.645,-.755));
          vec3 primary=normalize(lookDir+keyDir);
          vec3 secondary=normalize(lookDir+bounceDir);
          float spec1=dot(primary,flow)-.036;
          float spec2=dot(secondary,flow)+.072;
          float narrow=exp(-spec1*spec1*60.)*pow(max(0.,dot(primary,normal)),5.6);
          float roll=exp(-spec2*spec2*28.)*pow(max(0.,dot(secondary,normal)),3.5);
          vec3 yarn=vec3(.92,.945,1.)*narrow*.0414 + vec3(1.,.875,.728)*roll*.034;
          float warm=smoothstep(.017,.33,material.diffuseColor.r);
          reflectedLight.directSpecular+=yarn*(.62+1.12*warm)*(.15+.85*sky)*smoothstep(.043,.91,keyFlux)*anti;
        }
        float noseGlint=pow(strobe,91.)*smoothstep(.37,.93,clipLight);
        vec3 catchDir=normalize(lookDir+normalize(mat3(viewMatrix)*vec3(-.419,.677,1.68)));
        float catchLight=pow(max(0.,dot(normal,catchDir)),129.);
        float specNose=(.051*noseGlint+.329*glaze*catchLight)*skin;
        reflectedLight.directSpecular+=vec3(1.,.872,.846)*specNose*anti;
        reflectedLight.indirectSpecular+=vec3(.89,.917,1.)*.0062*edge*edge*edge*fabric*smoothstep(.14,.84,clipLight);
      `).replace('#include <tonemapping_fragment>',`
        #if defined(TONE_MAPPING)
          vec3 sceneColor=gl_FragColor.rgb;
          float gold=smoothstep(.28,.72,sceneColor.r)*smoothstep(.2,.6,sceneColor.g)*(1.-smoothstep(.09,.377,sceneColor.b));
          float filmWeight=mix(.347+.265*surfaceClass.y-.031*surfaceClass.x,.226,gold);
          vec3 core=NeutralToneMapping(sceneColor);
          vec3 film=AgXToneMapping(sceneColor*1.2);
          vec3 ink=mix(core,film,mix(filmWeight,.97,paleMode));
          float lum=dot(ink,vec3(.2126,.7152,.0722));
          gl_FragColor.rgb=clamp(pow(max(vec3(0.),mix(vec3(lum),ink,1.024)),vec3(1.082))*1.038,0.,1.);
        #endif
      `)
 }
 m.customProgramCacheKey=()=>faded?'cloud-pastel-v1':'cloud-v1'
}
function stageMode(mode){
 const matched=true
 const agile=mode!=='clay'&&(matched||cards.some(c=>c.pairs?.some(p=>p.ob.geometry.attributes.uv2&&p.ob.geometry.attributes.contactShape)))
 if(!rigStudio.length)return
 const sculpt=mode==='clay'
 const weights=sculpt?[.96,2.2,.92,2.42,.92]:agile?[1.19,2.64,.92,2.42,.92]:[1.04,1.55,.76,1.49,0]
 const dirs=(agile||sculpt)?[[0,0,0],[2.5,4.4,3.45],[-2,1.66,2.85],[-2.3,3.1,-2.45],[2.3,1.35,-2.7]]:[[0,0,0],[3.45,4.6,5.3],[-4,1.4,3.8],[-3,3.8,-4.8],[2.3,1.35,-2.7]]
 const shades=(agile||sculpt)?[0xfff8ef,0xfff4e6,0xe3eeff,0xffebe0,0xeaf1ff]:[0xfff7ef,0xfff6ed,0xd9e6ff,0xffe7cc,0xeaf1ff]
 rigStudio[0].groundColor.setHex((agile||sculpt)?0xf0daca:0xf3ede8)
 for(let j=0;j<weights.length;j++){
   const lamp=rigStudio[j];lamp.intensity=weights[j];lamp.color.setHex(shades[j])
   if(j){lamp.position.set(...dirs[j]);lamp.target.position.set(0,agile||sculpt||j===1?.48:0,0)}
 }
 scene.environmentIntensity=agile?.084:.39
 renderer.toneMappingExposure=sculpt?.91:agile?(mode==='tint'?1.095:.892):(mode==='clay'?.895:.97)
}
function forgeShading(shader){
  const materialName=this.userData.originalName||this.name||'';
  const grooming=/Sable|Fibre|发根|Locks|Charcoal/.test(materialName);
  const skin=materialName.includes('Complexion');
  const clay=this.userData.stone===true;
  const clayRGB=this.userData.clay?.baseColorFactor||[.689,.669,.651,1];
  shader.uniforms.wash={value:this.userData.wash?1.:0.};
  shader.uniforms.roomTransfer={value:new T.Vector4(...this.userData.lightingRange)};
  shader.uniforms.plaster={value:new T.Vector3().fromArray(clayRGB)};
  shader.uniforms.surfaceKind={value:new T.Vector3(grooming?1:0,skin?1:0,clay?1:0)};
  shader.vertexShader='uniform vec4 roomTransfer; varying float localVisibility; varying float bounceLight;\n'+shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vec2 room = clamp(uv * roomTransfer.xy + roomTransfer.zw,0.,1.); bounceLight=room.x * 1.59375; localVisibility = room.y;');
  shader.fragmentShader='uniform float wash;uniform vec3 plaster;uniform vec3 surfaceKind; varying float localVisibility; varying float bounceLight;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
    #include <color_fragment>
    if (wash>.01) {
      vec3 ink=max(diffuseColor.rgb, vec3(0.001));
      float t=.435+.158*surfaceKind.y-.042*surfaceKind.x;
      vec3 pigment=pow(ink,vec3(t))*pow(plaster,vec3(1.-t));
      vec3 white=mix(vec3(dot(pigment,vec3(.2126,.7152,.0722))),pigment,.795);
      diffuseColor.rgb=mix(ink,white,wash);
    }
  `).replace('#include <aomap_fragment>',`
    #include <aomap_fragment>
    float lightValue = max(0.022, bounceLight * bounceLight);
    vec3 direct = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
    float fibre = surfaceKind.x;
    float skin = surfaceKind.y;
    float stone = surfaceKind.z;
    vec3 wrap = mix(vec3(1.),vec3(1.026,.985,.969),skin);
    float cap = min(1.0,lightValue);
    // Preserve the turn of the cheeks, brow and nose after the baked skin diffusion.
    vec3 windowDir = normalize(mat3(viewMatrix)*vec3(.718,.641,.54));
    float sun = max(0.,dot(normal,windowDir));
    float contour = .717+.413*sun;
    wrap = mix(wrap,vec3(1.),stone);
    wrap *= mix(1.,contour,clamp(skin+.68*stone,0.,1.));
    float shadow = smoothstep(.01,.96,localVisibility);
    float contact = mix(.596+.134*skin+.063*fibre,.396+.14*fibre,stone);
    float relief = mix(contact,1.046,shadow);
    float chisel = .75+.44*sun;
    wrap *= mix(1.,chisel,stone*(1.-.82*fibre));
    reflectedLight.indirectDiffuse = direct * wrap * (0.292 + 0.039*skin + 0.048*fibre - 0.11*stone) * mix(1.,.437+.569*cap,max(skin,stone));
    reflectedLight.directDiffuse = material.diffuseColor * wrap * (pow(lightValue,1.045) * (0.719+0.154*fibre-0.102*stone) + (0.049-0.021*stone+0.052*fibre));
    reflectedLight.directSpecular *= (.163 + .354 * min(1.32,lightValue))* (1.-.403*fibre-.296*stone+.115*skin);
    reflectedLight.directSpecular *= mix(vec3(1.),vec3(1.,.89,.85),fibre);
    if(fibre>.5 && stone<.5){
      vec3 halfFront=normalize(windowDir+normalize(vViewPosition));
      float broad=pow(max(0.,dot(normal,halfFront)),21.);
      float grazing=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),2.);
      reflectedLight.indirectSpecular+=vec3(1.,.91,.849)*(.009*broad+.010*grazing)*smoothstep(.08,.71,lightValue);
    }
    if(skin>.5){
      vec3 halfDir = normalize(windowDir+normalize(vViewPosition));
      float sparkle=pow(max(0.,dot(normal,halfDir)),66.)*smoothstep(.41,.84,cap);
      reflectedLight.directSpecular += mix(vec3(1.,.89,.866),vec3(.686),stone) * .127 * sparkle;
    }
    reflectedLight.directDiffuse*=relief;
    reflectedLight.indirectDiffuse*=relief;
    reflectedLight.directSpecular*=mix(.66,1.,shadow);
  `).replace('#include <tonemapping_fragment>', `
    #if defined(TONE_MAPPING)
      if (surfaceKind.z<.5 && wash<.01){
        vec3 studioLin = gl_FragColor.rgb;
        float yellow = smoothstep(.28,.7,studioLin.r) * (1.-smoothstep(.08,.39,studioLin.b))*smoothstep(.21,.64,studioLin.g);
        float balance = mix(.428 + .275*surfaceKind.y, .174, yellow);
        vec3 natural=NeutralToneMapping(studioLin);
        vec3 film=AgXToneMapping(studioLin * 1.20);
        gl_FragColor.rgb=mix(natural,film,balance);
      }else{
        gl_FragColor.rgb=AgXToneMapping(gl_FragColor.rgb);
      }
    #endif
    float y = dot(gl_FragColor.rgb, vec3(0.2126,0.7152,0.0722));
    gl_FragColor.rgb = clamp(pow(max(vec3(0.0),mix(vec3(y),gl_FragColor.rgb,1.023)),vec3(1.081))*1.046,0.0,1.0);
  `);
}

// MILO-DUO shader and the two original, mesh-specific bounce fields.
// UV0 in these two imported casts contains the ambient and cavity samples.
const castPlaster={
  ivory:[.7454042,.7304608,.6938717,.58],
  shell:[.4019778,.381326,.3712377,.54],
  chalk:[.9473065,.9386857,.8796224,.48],
  pupil:[.1441285,.1499598,.1589608,.361],
  limbus:[.2383976,.2307401,.2345506,.44],
  satin:[.5457245,.5394795,.5209956,.49],
  iris:[.4735315,.4677838,.462077,.38],
  locks:[.6375968,.6307572,.6172066,.574],
  fabric:[.6938717,.6866853,.6653873,.76]
}
function sculptLook(m,geo){
 const n=m.name
 const locks=/^04\s+.*(?:发束|单丝|胎发)/.test(n),face=/面部/.test(n)
 let key='ivory',strength=1
 if(locks)key='locks'
 else if(/瞳孔/.test(n)){key='pupil';strength=.8}
 else if(/虹膜外环/.test(n)){key='limbus';strength=.8}
 else if(/虹膜/.test(n))key='iris'
 else if(/眼白/.test(n)){key='chalk';strength=.8}
 else if(/瞳光|晶粒|雪粒/.test(n))key='chalk'
 else if(/眉形|细眉|睫毛|唇线|鼻翼/.test(n))key='shell'
 else if(/眼缘/.test(n))key='satin'
 else if(/镜圈|玳瑁|铰链|镀膜|书包.*肩带|孔内|透气孔|螺口|砂纸/.test(n))key='iris'
 else if(/镜框|镜带|钉头|拉头|链齿|拉齿|铜|镍|镀铬|金属|铆接|锁边|鞋眼|夹口|扣眼|绳孔|肩带|油边|避震|轮架|螺丝|书包|针脚|弹片|铁圈|磨砂皮/.test(n))key='satin'
 else if(/衣|绒|衬|服|袋|布|领|裤|针织|绳|纱|帮|靴筒|鞋面|侧片|罗纹|过肩|裙|帽|开衫|袖|毛|手套|灯芯|植鞣|织物|针目|风琴|包边/.test(n)&&!/缝线|车线|明线|滚线|按扣|铜扣|压边|毛羽/.test(n))key='fabric'
 // Match the exposure of these denser strand bakes. Gain only affects the clay pass.
 if(locks)strength*=.729
 else if(key==='shell')strength*=.802
 else if(face||/耳廓|颈部|手背|腕|雀斑/.test(n))strength*=.907
 else if(/帽冠|帽檐|镜带|发圈|发绳|发夹|弹片|头箍|护目镜|镜框|木纹|枫木/.test(n))strength*=.80
 else if(/针织|开衫|绒线|羊圈绒|绞花|手套/.test(n))strength*=.993
 else if(key==='fabric')strength*=.935
 else if(key==='ivory')strength*=.956
 // Interlaced zipper teeth and rims are partly nested. Keep the narrow crevices
 // legible at full scale without lifting the open faces of the garment.
 const fill=/眼镜/.test(n)?.126:/拉链|拉齿|拉头|链齿|书包.*肩带/.test(n)?.063:/开衫|针织|绒线|毛羽|贴边/.test(n)?.023:0
 const tone=castPlaster[key]
 const clay=new T.MeshStandardMaterial({name:'Sculpt · '+n,color:new T.Color().fromArray(tone).multiplyScalar(strength),roughness:tone[3],metalness:0,vertexColors:false,side:T.DoubleSide,envMapIntensity:0,flatShading:m.flatShading||false})
 const uv=[m.map?.repeat?.x||1,m.map?.repeat?.y||1,m.map?.offset?.x||0,m.map?.offset?.y||0]
 clay.userData={originalName:locks?'Locks':face?'Complexion':n,lightingRange:uv,stone:true,wash:false}
 if(m.normalMap){
    clay.normalMap=m.normalMap
    clay.normalScale.copy(m.normalScale).multiplyScalar(.83)
 }
 clay.onBeforeCompile=function(shader,renderer){
    forgeShading.call(this,shader,renderer)
    shader.uniforms.clayFill={value:fill}
    shader.fragmentShader='uniform float clayFill;\n'+shader.fragmentShader.replace(
       'reflectedLight.indirectDiffuse*=relief;',
       'reflectedLight.indirectDiffuse*=relief; reflectedLight.indirectDiffuse+=material.diffuseColor*clayFill*(1.0-cap)*(1.0-cap);'
    )
    shader.vertexShader='attribute vec2 studioLighting;\n'+shader.vertexShader.replace('clamp(uv * roomTransfer.xy','clamp(studioLighting * roomTransfer.xy')
 }
 clay.customProgramCacheKey=()=> 'cast-neutral-sculpt-v3'
 return clay
}

function studioPair(m,ob){

 const tint=m.clone(),old=tint.onBeforeCompile
 tint.onBeforeCompile=function(shader,rend){
   old.call(this,shader,rend)
   shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',
     '#include <color_fragment>\n diffuseColor.rgb = mix(pow(max(diffuseColor.rgb, vec3(0.0)),vec3(.73)),vec3(.86,.795,.727), .405);')
 }
 tint.customProgramCacheKey=()=>m.customProgramCacheKey()+'-forma-tint'
 if(tint.metalness!=null)tint.metalness*=.28
 const geo=ob.geometry,hasOcclusion=!!(geo.attributes.uv1&&geo.attributes.color&&(/^\d\d\s+/.test(m.name))&&!m.aoMap)
 if(hasOcclusion&&geo.attributes.uv2){
    geo.setAttribute('contactShape',geo.attributes.uv1)
    gradeSurface(m,geo,false);gradeSurface(tint,geo,true)
    return {color:m,tint,clay:sculptLook(m,geo)}
 }
 const palette=[
  [/瞳光/,0xfafaf5],[/瞳孔/,0x626569],[/虹膜外环/,0x797a7d],[/虹膜/,0x939396],[/唇线/,0x817e7b],[/鼻翼/,0x777776],
  [/睫毛/,0x6f7173],[/眼缘/,0x979898],[/眉形|细眉/,0xc3bfbb],[/眼白/,0xeeeae5],[/雀斑/,0xc4c0b8]
 ]
 const base=(hasOcclusion&&palette.find(([pattern])=>pattern.test(m.name))?.[1])||0xddd9d5
 const clay=new T.MeshStandardMaterial({color:base,metalness:0,roughness:.74,side:m.side,flatShading:m.flatShading||false})
 if(hasOcclusion){
    geo.setAttribute('contactShape',geo.attributes.uv1)
    const scale=m.map?.repeat?.x||1,offset=m.map?.offset?.x||0
    if(m.normalMap){
      clay.normalMap=m.normalMap
      clay.normalScale.copy(m.normalScale).multiplyScalar(.83)
    }
    clay.onBeforeCompile=shader=>{
      shader.uniforms.contactTransfer={value:new T.Vector2(scale,offset)}
      shader.vertexShader='attribute vec2 contactShape; uniform vec2 contactTransfer; varying float contactLight;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n contactLight=clamp(contactTransfer.y+contactTransfer.x*contactShape.x,0.04,1.0);')
      shader.fragmentShader='varying float contactLight;\n'+shader.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\n diffuseColor.rgb*=.17+.83*contactLight;')
    }
    clay.customProgramCacheKey=()=> 'forma-contact-v1'
 }else if(m.alphaTest>0&&m.map){
    clay.map=m.map;clay.alphaTest=m.alphaTest
    clay.onBeforeCompile=shader=>{
     shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\n diffuseColor.rgb=diffuse;')
    }
 }

 return {color:m,tint,clay}
}
function setupStudioLights(){
 const env=new RoomEnvironment(),pmrem=new T.PMREMGenerator(renderer)
 scene.environment=pmrem.fromScene(env,.036).texture;scene.environmentIntensity=.39
 renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false
 env.dispose();pmrem.dispose()
 const sky=new T.HemisphereLight(0xfff7ef,0xf3ede8,1.04);scene.add(sky);rigStudio.push(sky)
 for(let [color,energy,x,y,z] of [[0xfff6ed,1.55,3.45,4.6,5.3],[0xd9e6ff,.76,-4,1.4,3.8],[0xffe7cc,1.49,-3,3.8,-4.8],[0xeaf1ff,0,2.3,1.35,-2.7]]){
   const light=new T.DirectionalLight(color,energy)
   light.position.set(x,y,z);scene.add(light);rigStudio.push(light);if(keyLight)scene.add(light.target)
   if(!keyLight){keyLight=light;light.target.position.set(0,.48,0);scene.add(light.target);light.shadow.mapSize.set(2048,2048);light.shadow.intensity=.38}
 }
}
