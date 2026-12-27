// Only the newly generated offline page receives this material adapter.
const forgePaint=__FORGE_PALETTE__;
const forgeModes=forgePaint.allowed.length===2?['clay','tint','color']:forgePaint.allowed;
for(const b of document.querySelectorAll('#modes button')){
 if(!forgeModes.includes(b.dataset.mode)){b.hidden=true;b.style.display='none'}
}
function forgePair(m,card){
 const info=forgePaint.palettes[cards.indexOf(card)]?.[m.name]||{};
 let role=info.role||'body';
 if(/眉形|细眉|眼缘|唇线|鼻翼|睫毛/.test(m.name))role='rim';
 const tone=forgePaint.tones[role]||forgePaint.tones.body;
 // A Wear attribute is an abrasion amount, not a black-to-white albedo.
 if(info.wear){
    m.color.fromArray(info.base);
    const channels=info.wear.map(n=>n.toFixed(5)).join(',');
    const prior=m.onBeforeCompile;
    m.onBeforeCompile=function(shader,r){
      prior.call(this,shader,r);
      const fragment='#include <color_fragment>';
      shader.fragmentShader=shader.fragmentShader.replace(fragment,
        '#if defined(USE_COLOR_ALPHA) || defined(USE_COLOR)\n diffuseColor.rgb*=mix(vec3(1.0),vec3('+channels+'),clamp(vColor.r,0.0,1.0));\n#endif\n'+'/* abrasion applied */'
      )
    };
    m.customProgramCacheKey=()=> 'forge-dye-'+channels;
 }
 if(role==='hair'){
    m.roughness=Math.min(.74,Math.max(.47,m.roughness));
    m.envMapIntensity=.18;
    if(m.emissive)m.emissive.multiplyScalar(.52);
    if(m.specularIntensity!==undefined)m.specularIntensity*=.32;
 }
 const result=materialPair(m),clay=result.clay;
 const depth=role==='hair' ? .81 : role==='rim' ? .66 : role==='pupil' ? .65 : role==='iris' ? .81 : 1;
 clay.color.setScalar(tone[0]*depth);clay.roughness=tone[1];clay.envMapIntensity=.28;
 const old=clay.onBeforeCompile;
 clay.onBeforeCompile=function(shader,r){
    old.call(this,shader,r);
    const include='#include <opaque_fragment>';
    shader.fragmentShader=shader.fragmentShader.replace(include,
      'outgoingLight=vec3(dot(outgoingLight,vec3(.2126,.7152,.0722)));\n'+include)
 };
 clay.customProgramCacheKey=()=> 'forge-plaster-2';
 if(info.wear){
    const fn=m.onBeforeCompile;
    result.tint.onBeforeCompile=function(shader,r){
      fn.call(this,shader,r);
      shader.fragmentShader=shader.fragmentShader.replace('/* abrasion applied */',
        'diffuseColor.rgb=mix(pow(max(diffuseColor.rgb,vec3(0.0)),vec3(.72)),vec3(.84,.79,.714),.38);')
    };
    result.tint.customProgramCacheKey=()=>m.customProgramCacheKey()+'-light'
 }
 return result;
}
