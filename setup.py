from Cython.Build import cythonize
from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext

# GCC/Clang spellings of the flags each extension needs.  MSVC ignores them
# (warning D9002), which silently drops C++17 and breaks `std::clamp`.
_MSVC_EQUIVALENTS = {
    "-std=c++17": "/std:c++17",
    # MSVC's default /fp:precise does not contract `a * b + c` into an FMA
    # (contraction needs an explicit /fp:contract), so no flag is required.
    "-ffp-contract=off": None,
}


class _PortableBuildExt(build_ext):
    def build_extensions(self) -> None:
        if self.compiler.compiler_type == "msvc":
            for ext in self.extensions:
                ext.extra_compile_args = [
                    flag
                    for arg in ext.extra_compile_args
                    if (flag := _MSVC_EQUIVALENTS.get(arg, arg)) is not None
                ]
        super().build_extensions()


setup(
    cmdclass={"build_ext": _PortableBuildExt},
    ext_modules=cythonize(
        [
            Extension(
                "flab2bp.layout._sequence_kernel",
                ["src/flab2bp/layout/_sequence_kernel.pyx"],
            ),
            Extension(
                "flab2bp.layout._geometric_kernel",
                ["src/flab2bp/layout/_geometric_kernel.pyx"],
                language="c++",
                extra_compile_args=["-std=c++17", "-ffp-contract=off"],
            ),
            Extension(
                "flab2bp.layout._junction_neighborhood",
                ["src/flab2bp/layout/_junction_neighborhood.pyx"],
                language="c++",
                extra_compile_args=["-std=c++17"],
            ),
            # `-ffp-contract=off` forbids fusing `a * b + c` into an FMA.  The
            # kernel has to round exactly where the Python reference rounds, and
            # an FMA rounds *less* -- which would disagree at the boundary, the
            # only place the overlap verdict is in doubt.
            Extension(
                "flab2bp.dsp._geometry_kernel",
                ["src/flab2bp/dsp/_geometry_kernel.pyx"],
                extra_compile_args=["-ffp-contract=off"],
            ),
        ],
        build_dir="build/cython",
        compiler_directives={"language_level": "3"},
    ),
)
