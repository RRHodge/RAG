UV		?= uv
PYTHON_VERSION	?= 3.12
VENV	?= .venv
MYPY_FLAGS		:= --warn-return-any \
				   --warn-unused-ignores \
				   --ignore-missing-imports \
				   --disallow-untyped-defs \
				   --check-untyped-defs


RUN		=
RM		=  rm -rf

all: lint-strict tests

help:
	@echo	make			-
	@echo	make install	-
	@echo	make run		-
	@echo	make debug		-
	@echo	clean			-
	@echo	lint			-
	@echo	lint-strict		-
	@echo	re				- fclean -> install -> all

install:


run:


debug:


clean:


fclean: clean


lint:


lint-strict:


test:


re:

.PHONY:

