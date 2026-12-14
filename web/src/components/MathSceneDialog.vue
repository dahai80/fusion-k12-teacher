<script setup lang="ts">
import { ref, watch } from 'vue'
import { NModal, NButton, NInput, NAlert, NSpin, NSpace } from 'naive-ui'
import { courseApi } from '@/api/endpoints'
import SceneCanvas from '@/components/SceneCanvas.vue'

const props = defineProps<{
    show: boolean
    initialText: string
}>()

const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const problemText = ref('')
const scene = ref<any>(null)
const compiling = ref(false)
const compileError = ref('')

watch(() => props.show, (v) => {
    if (v) {
        problemText.value = props.initialText || ''
        if (problemText.value.trim()) compile()
        else { scene.value = null; compileError.value = '' }
    }
})

async function compile() {
    if (!problemText.value.trim()) return
    compiling.value = true
    compileError.value = ''
    scene.value = null
    try {
        scene.value = await courseApi.sceneCompile('math', { problem_text: problemText.value })
        if (scene.value && scene.value.error) {
            compileError.value = String(scene.value.error)
        }
    } catch (e: any) {
        compileError.value = String(e?.message || e)
    } finally {
        compiling.value = false
    }
}

function close() {
    emit('update:show', false)
}
</script>

<template>
    <n-modal :show="props.show" preset="card" title="题目动画演示" style="width: 900px; max-width: 95vw"
        @update:show="emit('update:show', $event)">
        <n-space vertical size="medium">
            <n-input v-model:value="problemText" type="textarea" :rows="3"
                placeholder="输入任意 K12 数学题, 点击「编译并播放」生成动画..." />
            <n-space>
                <n-button type="primary" :loading="compiling" @click="compile">编译并播放</n-button>
                <n-button quaternary @click="close">关闭</n-button>
            </n-space>
            <n-alert v-if="compileError" type="error" :bordered="false">编译失败: {{ compileError }}</n-alert>
            <div v-if="compiling" style="display: flex; justify-content: center; padding: 32px 0">
                <n-spin size="medium" />
            </div>
            <template v-if="scene && !scene.error && !compiling">
                <scene-canvas :scene="scene" />
            </template>
        </n-space>
    </n-modal>
</template>
