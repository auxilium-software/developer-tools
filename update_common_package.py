import os
import re
import subprocess

from dotenv import load_dotenv


def run_command(repo_path: str, args: list[str]) -> None:
    result = subprocess.run(
        args,
        cwd=repo_path,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise Exception(
            f"Command failed: {' '.join(args)}\n{result.stderr}"
        )


def get_project_file(env_key: str, project_key: str) -> str:
    base_dir = os.getenv(env_key)
    if base_dir is None:
        raise Exception(f"\"{env_key}\" is not set in .env")

    return os.path.join(base_dir, project_key, f"{project_key}.csproj")


def update_version(env_key: str, project_key: str, new_version: str) -> None:
    base_dir = os.getenv(env_key)
    if base_dir is None:
        raise Exception(f"\"{env_key}\" is not set in .env")

    project_dir = os.path.join(base_dir, project_key)
    file_path = os.path.join(project_dir, f"{project_key}.csproj")

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r'(<PackageReference Include="AuxiliumSoftware\.AuxiliumServices\.Common" Version=")(.+?)(" ?/>)'
    match = re.search(pattern, content)

    if not match:
        raise Exception(f"{project_key}: Version reference not found")

    current_version = match.group(2)

    if current_version == new_version:
        print(f"{project_key}: already up-to-date ({current_version})")
        return

    print(f"{project_key}: {current_version} -> {new_version}")

    updated_content = re.sub(
        pattern,
        rf'\g<1>{new_version}\g<3>',
        content
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(updated_content)

    commit_message = f"automated: update AuxiliumServices.Common to {new_version}"

    run_command(project_dir, ["dotnet", "build"])

    run_command(project_dir, ["git", "add", file_path])
    run_command(project_dir, ["git", "commit", "-m", commit_message])
    # run_git_command(project_dir, ["push"])


def update_files() -> None:
    common_file_path = get_project_file('DIR_C', "AuxiliumSoftware.AuxiliumServices.Common")

    with open(common_file_path, "r", encoding="utf-8") as f:
        content = f.read()

    match = re.search(r'<Version>(.*?)</Version>', content)
    if not match:
        raise Exception('Common project version not found')

    current_version = match.group(1)

    print(f"Version to update to: {current_version}\n")

    update_version("DIR_API", "AuxiliumSoftware.AuxiliumServices.API", current_version)
    update_version("DIR_API", "AuxiliumSoftware.AuxiliumServices.API.Tests", current_version)
    update_version("DIR_AT", "AuxiliumSoftware.AuxiliumServices.AdministrationTools", current_version)
    update_version("DIR_TR", "AuxiliumSoftware.AuxiliumServices.BackgroundTaskRunner", current_version)


def main() -> None:
    load_dotenv()
    update_files()


if __name__ == "__main__":
    main()
