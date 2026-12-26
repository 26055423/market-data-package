"""Local inspection, projection and packaging."""
import argparse
import json
from pathlib import Path
import mdp


def main():
 parser = argparse.ArgumentParser(prog="mdp")
 commands = parser.add_subparsers(required=True, dest="action")
 for name in ("inspect","pack","seek"):
  action = commands.add_parser(name)
  action.add_argument("file")
  if name=="pack":
   action.add_argument("output")
  if name=="seek":
   action.add_argument("recording")
   action.add_argument("ms",type=int)
 args = parser.parse_args()
 try:
  package, resources = mdp.load(args.file)
  if args.action=="pack":
   mdp.save(Path(args.output),package,resources)
  elif args.action=="seek":
   print(json.dumps(mdp.project(package,args.recording,args.ms),ensure_ascii=False,indent=2))
  else:
   print(json.dumps(mdp.inspect(package),ensure_ascii=False,indent=2))
 except (OSError,ValueError,KeyError) as error:
  parser.error(str(error))


if __name__=="__main__":
 main()
