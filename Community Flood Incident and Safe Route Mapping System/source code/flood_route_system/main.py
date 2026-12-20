"""Entry point:  python main.py [--load-sample] [--set-pin] [--data-dir DIR]"""
import argparse
import os

from flood_system.cli import FloodRouteApp


def main():
    parser = argparse.ArgumentParser(description="Community Flood Incident and Safe Route Mapping System")
    parser.add_argument("--load-sample", action="store_true",
                        help="load the ILLUSTRATIVE sample network (18 locations)")
    parser.add_argument("--set-pin", action="store_true",
                        help="create or change the authorization PIN, then exit")
    parser.add_argument("--data-dir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"),
                        help="folder for network.json and auth.json (default: ./data)")
    args = parser.parse_args()

    app = FloodRouteApp(args.data_dir)
    if args.set_pin:
        app.set_pin_flow()
        return
    if not app.load_saved():
        return
    if args.load_sample:
        app.load_sample()
    app.run()


if __name__ == "__main__":
    main()
