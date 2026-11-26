import invoke
import shutil
import pathlib

import utils
import utils.doc_creator

PROJECT_NAME = 'Подстолье'
PROJECT_DIR = pathlib.Path(__file__).parent
PROJECT_PATH = PROJECT_DIR / f'{PROJECT_NAME}.SLDPRT'
DOC_FOLDER = PROJECT_DIR / 'DOC' / PROJECT_NAME


@utils.sw_task(doc_string=f"Clear folder with '{PROJECT_NAME}'-project documentation")
def clear_doc_folder(ctx):
    shutil.rmtree(DOC_FOLDER, ignore_errors=True)


@utils.sw_task(doc_string=f"Prepare solid-bodies-saving-groups for '{PROJECT_NAME}'-project")
def parse_saving_groups(ctx):
    if not hasattr(ctx, 'saving_groups'):
        unique_bodies_manager = utils.UniqueBodiesManager()
        unique_bodies_manager.add_from_project(PROJECT_PATH)
        saving_groups = utils.prepare_saving_groups(unique_bodies_manager.unique_bodies)
        setattr(ctx, 'saving_groups', saving_groups)


@utils.sw_task(doc_string=f"Prepare manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def prepare_manufacturing_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / PROJECT_NAME
    shutil.rmtree(doc_folder, ignore_errors=True)

    steel_profile_tube_50_50_4mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_profile_tube_50_50_4mm.prepare_data([f"{PROJECT_NAME} .+"], step=True, dxf=False, save_folder_opt=doc_folder)

    utils.doc_creator.CNCMetalLaserCuttingDocCreator(PROJECT_NAME) \
        .add_50_50_4mm_steel_profile_tube_table(steel_profile_tube_50_50_4mm) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                 archive_dir=doc_folder.parent,
                                 archive_name=f"ТЗ на производство элементов для Подстолья",
                                 archive_type='zip',
                                 add_date=True)


@utils.sw_task(doc_string=f"Make complex documentation for '{PROJECT_NAME}'",
               pre=[clear_doc_folder, parse_saving_groups, prepare_manufacturing_doc])
def make_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')
    assert utils.scan_unused_saving_group(
        saving_groups,
        skip_elements=[
            f"{PROJECT_NAME} фурнитура фур-ПП-подшипник",
            f"{PROJECT_NAME} фурнитура фур-ПП-п-часть",
        ])


collection = invoke.Collection()
collection.add_task(parse_saving_groups, name="parse-saving-groups")
collection.add_task(prepare_manufacturing_doc, name="prepare-manufacturing-doc")
collection.add_task(make_doc, name="make-doc")
