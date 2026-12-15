{
  description = "rpl: rename files or replace text inside them with a tiny, composable rule language";

  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      packages = forAll (pkgs: rec {
        rpl = pkgs.python3Packages.buildPythonApplication {
          pname = "rpl";
          version = "1.0.0";
          pyproject = true;
          src = self;
          build-system = [ pkgs.python3Packages.setuptools ];
          nativeCheckInputs = [ pkgs.python3Packages.pytestCheckHook ];
          preCheck = ''
            export HOME=$TMPDIR
            patchShebangs bin install.sh
          '';
          # The agent skill, for whoever wants to link it into ~/.claude/skills.
          postInstall = ''
            mkdir -p $out/share/rpl
            cp -r skills $out/share/rpl/
          '';
          meta = {
            description = "Rename files or replace text inside them with a tiny, composable rule language";
            homepage = "https://github.com/ZeroCode0c/rpl";
            license = pkgs.lib.licenses.mit;
            mainProgram = "rpl";
          };
        };
        default = rpl;
      });
    };
}
