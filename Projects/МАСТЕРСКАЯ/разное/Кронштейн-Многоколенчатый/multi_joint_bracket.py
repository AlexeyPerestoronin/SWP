import re
import invoke
import pathlib
import shutil

import utils
import utils.doc_creator

from pyswx.api.sldworks.interfaces import IComponent2

PROJECT_NAME = 'Кронштейн-Многоколенчатый'
ASSEMBLY_NAME = 'Кронштейн-Многоколенчатый-Сборка'
PROJECT_DIR = pathlib.Path(__file__).parent
PROJECT_PATH = PROJECT_DIR / f'{ASSEMBLY_NAME}.SLDASM'
DOC_FOLDER = PROJECT_DIR / 'DOC' / PROJECT_NAME
QUANTITY = lambda x: x * 2


class SkipAssemblyComponents(utils.AssemblyComponentsFilter):

    def __call__(self, component: IComponent2, level: int) -> bool:
        component_name = component.name2
        configuration_name = component.referenced_configuration
        is_pass = False
        if level == 0: is_pass = bool(re.match(f"{PROJECT_NAME}", component_name))

        if is_pass:
            utils.logger.info.log_line(f"{level}-level assembly component '{component_name} ({configuration_name})' passed")
        else:
            utils.logger.warning.log_line(f"{level}-level assembly component-'{component_name} ({configuration_name})' NOT passed")
        return is_pass


@utils.sw_task(doc_string=f"Prepare solid-bodies-saving-groups for '{PROJECT_NAME}'-project")
def parse_saving_groups(ctx):
    if not hasattr(ctx, 'saving_groups'):
        saving_groups = utils.prepare_saving_groups_for_project(PROJECT_PATH, SkipAssemblyComponents())
        setattr(ctx, 'saving_groups', saving_groups)


@utils.sw_task(doc_string=f"Prepare metal-manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def prepare_metal_manufacturing_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / 'Metal'
    shutil.rmtree(doc_folder, ignore_errors=True)

    steel_profile_tube_40_20_2mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_profile_tube_40_20_2mm.prepare_data([rf"{PROJECT_NAME} кронштейн штанга-т\d"], step=True, dxf=False, save_folder_opt=doc_folder, quantity_evaluator=QUANTITY)

    steel_4mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_4mm.prepare_data([rf"{PROJECT_NAME} кронштейн (ушко|скоба-т\d)"], step=True, dxf=True, save_folder_opt=doc_folder, quantity_evaluator=QUANTITY)

    utils.doc_creator.CNCMetalLaserCuttingDocCreator(PROJECT_NAME) \
        .add_40_20_2mm_steel_profile_tube_table(steel_profile_tube_40_20_2mm) \
        .add_4mm_steel_sheet_table(steel_4mm) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                 archive_dir=DOC_FOLDER.parent,
                                 archive_name=f"ТЗ на производство металлических деталей для {PROJECT_NAME}",
                                 archive_type='zip',
                                 add_date=True)


@utils.sw_task(doc_string=f"Prepare plastic-manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def prepare_plastic_manufacturing_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / 'Plastic'
    shutil.rmtree(doc_folder, ignore_errors=True)

    pla = utils.doc_creator.StandardElementsTable(saving_groups)
    pla.prepare_data([f"{PROJECT_NAME} держатель-нагревателя .*"], step=True, dxf=False, save_folder_opt=doc_folder)

    utils.doc_creator.CNC3DPrintingDocCreator(f"{PROJECT_NAME}") \
        .add_PLA(pla) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                archive_dir=DOC_FOLDER.parent,
                                archive_name=f"ТЗ на производство пластиковых деталей для {PROJECT_NAME}",
                                archive_type='zip',
                                add_date=True)


@utils.sw_task(doc_string=f"Make complex documentation for '{PROJECT_NAME}'",
               pre=[prepare_metal_manufacturing_doc, prepare_plastic_manufacturing_doc])
def make_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')
    assert utils.scan_unused_saving_group(saving_groups, skip_elements=[])

collection = invoke.Collection()
collection.add_task(prepare_metal_manufacturing_doc)
collection.add_task(prepare_plastic_manufacturing_doc)
collection.add_task(make_doc)
