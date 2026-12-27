"""Rebuild active designs. Preserve all original scad_output and navigation files."""
import argparse
import os
from working_populate import ROOT


def main(**kwargs):
    kwargs.setdefault("filter","")
    kwargs.setdefault("workers",3)
    kwargs.setdefault("slice_profiles",False)
    kwargs.setdefault("browser",False)
    if kwargs["workers"] < 1 or not __debug__:
        raise ValueError("Use at least one worker and enable Python assertions")
    os.chdir(ROOT)
    import working_oomp_populate
    import working_oomp
    import working_scad
    import working_3mf
    import working_template
    import working_render
    import working_assembly
    import working_readmes
    import working_validate
    for module in (working_oomp_populate,working_oomp,working_scad,working_3mf,
                   working_template,working_render,working_assembly,working_readmes,working_validate):
        print(module.__name__,flush=True)
        module.main(**kwargs)
    if kwargs["browser"]:
        import working_browser
        working_browser.main(**kwargs)


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filter",default="")
    parser.add_argument("--workers",type=int,default=3)
    parser.add_argument("--slice",action="store_true",dest="slice_profiles")
    parser.add_argument("--browser",action="store_true")
    parser.add_argument("--scad",action="store_true",help="Independently recompile published SCAD for comparison")
    main(**vars(parser.parse_args()))


if __name__=="__main__":
    cli()
    import working_showcase
    working_showcase.main(render=True)
