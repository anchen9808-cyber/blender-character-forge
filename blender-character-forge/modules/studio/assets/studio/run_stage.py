"""Single Blender session. Only files inside our own temporary directory are written."""
import sys, os, time, json, runpy
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
root=here.parents[3]
sys.path[:0]=[str(here),str(root/'modules'/'atelier'/'assets'/'atelier'/'core'),str(root/'modules'/'face'/'assets'),str(root/'scripts')]
def main():
    folder,device,samples,quality,*steps=sys.argv[sys.argv.index('--')+1:]
    folder=Path(folder).resolve(strict=True)
    for part in ('meta','raw','blocks','reports','glb','light/flow','light/bounce'):
        (folder/part).mkdir(parents=True,exist_ok=True)
    os.environ.update(BF_WORK=str(folder),BF_LOOK=str(folder/'light'),F_TAG='fine',F_QUALITY=quality,F_LIGHT='studio',
                      FORGE_BAKE_DEVICE=device,FORGE_BAKE_COUNT=samples,F_REL='studio')
    start=time.perf_counter()
    for key in ('geometry','proxy','combguides','lumibake','softfield','webcast'):
        if steps and key not in steps:continue
        print('STAGE',key,round(time.perf_counter()-start,1),flush=True)
        if key=='geometry':runpy.run_path(str(here/(key+'.py')),run_name='forge_run')
        if key=='proxy':
            import proxy
            proxy.process(1)
        elif key=='combguides':
            import combguides
            combguides.gather(1)
        elif key=='lumibake':
            import lumibake
            lumibake.lit('fine',1,int(samples),folder/'light'/'bounce'/'studio')
        elif key=='softfield':
            import softfield
            softfield.process(1,'fine','studio')
        elif key=='webcast':
            import webcast
            webcast.build(1)
        import gc
        gc.collect()
    print('STUDIO DONE',round(time.perf_counter()-start,2),flush=True)
if __name__=='__main__':main()
