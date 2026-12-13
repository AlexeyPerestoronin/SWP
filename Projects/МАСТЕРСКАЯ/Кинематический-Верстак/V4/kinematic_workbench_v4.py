import re
import invoke
import shutil
import pathlib

import utils
import utils.doc_creator

from pyswx.api.sldworks.interfaces import IComponent2  # pyright: ignore[reportMissingImports]

PROJECT_NAME = 'Верстак-Сборка'
PROJECT_DIR = pathlib.Path(__file__).parent
PROJECT_PATH = PROJECT_DIR / f'{PROJECT_NAME}.SLDASM'
DOC_FOLDER = PROJECT_DIR / 'DOC'


class PassOnlyBasePart(utils.AssemblyComponentsFilter):

    def __init__(self):
        self.__count_1 = 0
        self.__count_2 = 0

    def __call__(self, component: IComponent2, level: int) -> bool:
        component_name = component.name2
        configuration_name = component.referenced_configuration
        is_pass = False
        # if level == 0:
        #     is_pass = True
        # elif level == 1:
        #     is_pass = bool(re.match(r".*Основа-\d", component_name))
        # else:
        #     raise Exception("unexpected assembly level")

        if configuration_name == 'с-скоба':
            is_pass = True

        if is_pass:
            utils.logger.info.log_line(f"{level}-level assembly component '{component_name} ({configuration_name})' passed")
        else:
            utils.logger.warning.log_line(f"{level}-level assembly component-'{component_name} ({configuration_name})' NOT passed")
        return is_pass


@utils.sw_task(doc_string=f"Prepare solid-bodies-saving-groups for '{PROJECT_NAME}'-project")
def parse_saving_groups(ctx):
    if not hasattr(ctx, 'saving_groups'):
        saving_groups = utils.prepare_saving_groups_for_project(PROJECT_PATH, PassOnlyBasePart())
        setattr(ctx, 'saving_groups', saving_groups)


@utils.sw_task(doc_string=f"Prepare metal-manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def special(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / PROJECT_NAME / 'Metal'
    shutil.rmtree(doc_folder, ignore_errors=True)

    steel_sheet_4mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_sheet_4mm.prepare_data([r"Основа сборочная-скоба-с\d-тип"], step=True, dxf=True, save_folder_opt=doc_folder)

    utils.doc_creator.CNCMetalLaserCuttingDocCreator(PROJECT_NAME) \
        .add_4mm_steel_sheet_table(steel_sheet_4mm) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                 archive_dir=doc_folder.parent,
                                 archive_name=f"ТЗ на производство дополнительных сборочных скоб для {PROJECT_NAME}",
                                 archive_type='zip',
                                 add_date=True)


@utils.sw_task(doc_string=f"Prepare metal-manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def prepare_metal_manufacturing_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / PROJECT_NAME / 'Metal'
    shutil.rmtree(doc_folder, ignore_errors=True)

    steel_profile_tube_50_50_4mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_profile_tube_50_50_4mm.prepare_data([f"Основа пт-(опоры|продольные|поперечные) .+"], step=True, dxf=False, save_folder_opt=doc_folder)

    steel_sheet_4mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_sheet_4mm.prepare_data([
        r"Основа (кронштейн-столешницы|кронштейн-колеса) .+",
        r"Основа сборочная-скоба-(г|т)-тип",
    ], step=True, dxf=True, save_folder_opt=doc_folder)

    steel_sheet_6mm = utils.doc_creator.StandardElementsTable(saving_groups)
    steel_sheet_6mm.prepare_data([r"Основа столешница с-м-лист.+"], step=True, dxf=True, save_folder_opt=doc_folder)

    utils.doc_creator.CNCMetalLaserCuttingDocCreator(PROJECT_NAME) \
        .add_50_50_4mm_steel_profile_tube_table(steel_profile_tube_50_50_4mm) \
        .add_4mm_steel_sheet_table(steel_sheet_4mm) \
        .add_6mm_steel_sheet_table(steel_sheet_6mm) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                 archive_dir=doc_folder.parent,
                                 archive_name=f"ТЗ на производство металлических элементов для {PROJECT_NAME}",
                                 archive_type='zip',
                                 add_date=True)


@utils.sw_task(doc_string=f"Prepare wood-manufacturing documentation for the project '{PROJECT_NAME}'", pre=[parse_saving_groups])
def prepare_wood_manufacturing_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')

    doc_folder = DOC_FOLDER / PROJECT_NAME / 'Wood'
    shutil.rmtree(doc_folder, ignore_errors=True)

    polywood_sheet_16mm = utils.doc_creator.StandardElementsTable(saving_groups)
    polywood_sheet_16mm.prepare_data([
        r"Основа столешница с-д-лист.+",
        r"Основа полочки .+",
    ], step=True, dxf=True, save_folder_opt=doc_folder)

    polywood_sheet_16mm_material_info = utils.doc_creator.MaterialInfoTable()
    polywood_sheet_16mm_material_info.prepare_data([
        ["материал", "Фанера"],
        ["толщина", "16мм"],
        ["сорт", "2 сорт"],
        ["размер", "2500x1250мм"],
    ])

    utils.doc_creator.CNCWoodMillingDocCreator(PROJECT_NAME) \
        .add_table('Фанера 16мм', polywood_sheet_16mm, polywood_sheet_16mm_material_info) \
        .create(doc_folder)

    assert utils.prepare_archive(root_dir=doc_folder,
                                 archive_dir=doc_folder.parent,
                                 archive_name=f"ТЗ на производство деревянных элементов для {PROJECT_NAME}",
                                 archive_type='zip',
                                 add_date=True)


@utils.sw_task(doc_string=f"Make complex documentation for '{PROJECT_NAME}'",
               pre=[parse_saving_groups, prepare_metal_manufacturing_doc, prepare_wood_manufacturing_doc])
def make_doc(ctx):
    saving_groups = getattr(ctx, 'saving_groups')
    assert utils.scan_unused_saving_group(saving_groups, skip_elements=[])


collection = invoke.Collection()
collection.add_task(special)
collection.add_task(parse_saving_groups)
collection.add_task(prepare_metal_manufacturing_doc)
collection.add_task(prepare_wood_manufacturing_doc)
collection.add_task(make_doc)
