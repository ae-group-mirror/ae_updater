"""
application environment updater API
===================================

see section :ref:`application environment updater` for more infos and examples.
"""
import os

from ae.base import dedefuse                                                                    # type: ignore
from ae.system import module_attr, os_platform                                                  # type: ignore
from ae.paths import copy_files, move_files, coll_folders, Collector                            # type: ignore


__version__ = '0.4.21'


def check_all(copy_src_path: str = 'ae_updater_copies', copy_over_src_path: str = 'ae_updater_over_copies',
              move_src_path: str = 'ae_updater_moves', move_over_src_path: str = 'ae_updater_over_moves',
              dst_folder: str = "{usr}") -> list[str]:
    """ check all outstanding scripts to be executed and files to be moved/overwritten.

    :param copy_src_path:       path to the source folder / directory where the files get copied from. if not specified
                                or if you pass an empty string, then 'ae_updater_copies' will be used.
    :param copy_over_src_path:  path to the source folder / directory where the files get copied from and overwritten
                                to. if not specified then 'ae_updater_over_copies' will be used.
    :param move_src_path:       path to the source folder / directory where the files get moved from. if not specified
                                or if you pass an empty string, then 'ae_updater_moves' will be used.
    :param move_over_src_path:  path to the source folder / directory where the files get moved from and overwritten to.
                                if not specified, then :data:`'ae_updater_over_moves'` will be used.
    :param dst_folder:          path to the destination folder / directory where the files get moved to. if not
                                specified or if you pass an empty string, then the user data/preferences path ({usr})
                                will be used. this argument may get overwritten for source folder names specifying the
                                data-driven ``'ToPath__'`` argument.
    :return:                    list of processed (copied, moved or overwritten) files, with their destination path.
    """
    check_local_updates()

    check_local_pre_app_runs()

    processed = []
    processed += check_copies(src_path=copy_src_path, dst_path=dst_folder)
    processed += check_copies(src_path=copy_over_src_path, dst_path=dst_folder, overwrite=True)
    processed += check_moves(src_path=move_src_path, dst_path=dst_folder)
    processed += check_moves(src_path=move_over_src_path, dst_path=dst_folder, overwrite=True)

    return processed


def check_copies(src_path: str = 'ae_updater_copies', dst_path: str = "{usr}", overwrite: bool = False) -> list[str]:
    """ check on new or missing files to be copied from src_folder to the dst_folder.

    :param src_path:            path to the source folder / directory where the files get copied from. if not specified
                                then 'ae_updater_copies' will be used.
    :param dst_path:            path to the destination folder / directory where the files get copied to. if not
                                specified or if you pass an empty string, then the user data/preferences path ({usr})
                                will be used. this argument may get overwritten for source folder names specifying the
                                data-driven ``'ToPath__'`` argument.
    :param overwrite:           pass `True` to overwrite existing files in the destination folder/directory. on `False`
                                the files will only get copied if they do not exist in the destination.
    :return:                    list of copied files, with their destination path.
    """
    processed = []
    for src_folder, dst_folder in source_destination_paths(src_path, dst_path):
        processed += copy_files(src_folder, dst_folder, overwrite=overwrite)
    return processed


def check_moves(src_path: str = 'ae_updater_moves', dst_path: str = "{usr}", overwrite: bool = False) -> list[str]:
    """ check on missing files to be moved from src_folder to the dst_folder.

    :param src_path:            path to the source folder / directory where the files get moved from. if not specified,
                                then 'ae_updater_moves' will be used. note that the source folder itself will
                                neither be moved nor removed (but will be empty after the operation is finished).
    :param dst_path:            path to the destination folder/directory where the files get moved to. if not specified
                                or if you pass an empty string, then the user data/preferences path ({usr}) will be
                                used. this argument may get overwritten for source folder names specifying the
                                data-driven ``'ToPath__'`` argument.
    :param overwrite:           pass `True` to overwrite existing files in the destination folder/directory. on `False`
                                the files will only get moved if they do not exist in the destination.
    :return:                    list of moved files, with their destination path.
    """
    processed = []
    for src_folder, dst_folder in source_destination_paths(src_path, dst_path):
        processed += move_files(src_folder, dst_folder, overwrite=overwrite)
    return processed


def check_local_updates() -> bool:
    """ check if ae_updater script exists in the current working directory to be executed and deleted (one-off update).

    :return:                    return value of the executed `run_updater` function (`True` if the module
                                'ae_updater' can be loaded/imported and contains this function).
                                return `False` if `run_updater` could not be loaded/executed or returns `False`.
    """
    func = module_attr('ae_updater', 'run_updater')
    ret = bool(func()) if callable(func) else False
    if ret:
        os.remove('ae_updater' + '.py')
    return ret


def check_local_pre_app_runs() -> bool:
    """ check if a pre-app-run-script exists in the current working directory to be executed on/before app startup.

    :return:                    return value of the executed `run_updater` function (if the module
                                `'ae_pre_app_run'` can be loaded/imported and contains this function),
                                else `False`.
    """
    func = module_attr('ae_pre_app_run', 'run_updater')
    return bool(func()) if callable(func) else False


def source_destination_paths(src_folder_prefix: str, default_dst_folder: str) -> list[tuple[str, str]]:
    """ collect source folders and determine destination folders for each of them.

    :param src_folder_prefix:   source folder name without folder-name-args.
    :param default_dst_folder:  destination folder default (if not specified in folder-name-args).
    :return:                    list of source and destination folders to process.
    """
    if src_folder_prefix.endswith("/"):
        src_folder_prefix = src_folder_prefix[:-1]
    paths = []

    coll = Collector(item_collector=coll_folders)
    coll.collect('{cwd}', append=src_folder_prefix + '*')
    for src_path in coll.paths:
        _folder_prefix, *folder_name_args = src_path.split('___')
        dst_path = default_dst_folder
        process_folder = True
        for arg_name_val in folder_name_args:
            if arg_name_val.startswith('ToPath__'):
                dst_path = dedefuse(arg_name_val[len('ToPath__'):])
            elif arg_name_val.startswith('OnOS__'):
                process_folder = arg_name_val[len('OnOS__'):] == os_platform
        if process_folder:
            paths.append((src_path, dst_path))

    return paths
