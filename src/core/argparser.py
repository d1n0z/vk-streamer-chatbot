from argparse import ArgumentParser


argparser = ArgumentParser()
argparser.add_argument("-p", "--port", type=int, default=5000, help="Port to run on")
argparser.add_argument("--host", type=str, default="127.0.0.1", help="Host to run on")
